import hashlib
import os
import time
from pathlib import Path
from threading import Lock

import chromadb
from google import genai
from google.genai import types

from app.chunking import chunk_pages
from app.document_loader import load_pdf_pages

_COLLECTION_NAME = "finbase_financial_knowledge"
_EMBEDDING_MODEL = "gemini-embedding-001"


class VectorStore:
    def __init__(self, path: Path, model_name: str = _EMBEDDING_MODEL):
        path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(path))
        self.collection = self.client.get_or_create_collection(
            name=_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        self.model_name = model_name if model_name.startswith("gemini-embedding") else _EMBEDDING_MODEL
        self._genai_client: genai.Client | None = None
        self._model_lock = Lock()
        self._index_lock = Lock()

    @property
    def genai_client(self) -> genai.Client:
        if self._genai_client is None:
            with self._model_lock:
                if self._genai_client is None:
                    api_key = os.getenv("GEMINI_API_KEY")
                    if not api_key:
                        raise RuntimeError("GEMINI_API_KEY is not configured.")
                    self._genai_client = genai.Client(api_key=api_key)
        return self._genai_client

    def _embed(self, texts: list[str], task_type: str) -> list[list[float]]:
        vectors: list[list[float]] = []
        batch_size = 50
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            for attempt in range(4):
                try:
                    response = self.genai_client.models.embed_content(
                        model=self.model_name,
                        contents=batch,
                        config=types.EmbedContentConfig(task_type=task_type),
                    )
                    vectors.extend([item.values for item in response.embeddings])
                    break
                except Exception as exc:
                    if "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc):
                        if attempt == 3:
                            raise
                        time.sleep(35)
                    else:
                        raise
        return vectors

    @property
    def count(self) -> int:
        return self.collection.count()

    def ensure_indexed(self, data_dir: Path) -> int:
        """Index all configured source PDFs once, on first use of an empty store."""
        if self.count:
            return self.count
        with self._index_lock:
            if self.count:
                return self.count
            pages = load_pdf_pages(data_dir)
            chunks = chunk_pages(pages)
            if not chunks:
                return 0
            texts = [item["text"] for item in chunks]
            embeddings = self._embed(texts, task_type="RETRIEVAL_DOCUMENT")
            ids, metadatas = [], []
            for index, chunk in enumerate(chunks):
                metadata = chunk["metadata"]
                digest = hashlib.sha256(texts[index].encode("utf-8")).hexdigest()[:16]
                ids.append(f"{metadata['source']}:{metadata['page']}:{index}:{digest}")
                metadatas.append(metadata)
            for start in range(0, len(chunks), 400):
                end = start + 400
                self.collection.add(
                    ids=ids[start:end],
                    documents=texts[start:end],
                    metadatas=metadatas[start:end],
                    embeddings=embeddings[start:end],
                )
            return self.count

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        if not self.count:
            return []
        query_embedding = self._embed([query], task_type="RETRIEVAL_QUERY")[0]
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.count),
            include=["documents", "metadatas", "distances"],
        )
        matches = []
        for document, metadata, distance in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            matches.append({"text": document, "metadata": metadata, "distance": float(distance)})
        return matches