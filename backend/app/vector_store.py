import hashlib
from pathlib import Path
from threading import Lock

import chromadb
from sentence_transformers import SentenceTransformer

from app.chunking import chunk_pages
from app.document_loader import load_pdf_pages

_COLLECTION_NAME = "finbase_financial_knowledge"


class VectorStore:
    def __init__(self, path: Path, model_name: str):
        path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(path))
        self.collection = self.client.get_or_create_collection(
            name=_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        self.model_name = model_name
        self._model: SentenceTransformer | None = None
        self._model_lock = Lock()
        self._index_lock = Lock()

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            with self._model_lock:
                if self._model is None:
                    self._model = SentenceTransformer(self.model_name)
        return self._model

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
            embeddings = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()
            ids, metadatas = [], []
            for index, chunk in enumerate(chunks):
                metadata = chunk["metadata"]
                digest = hashlib.sha256(texts[index].encode("utf-8")).hexdigest()[:16]
                ids.append(f"{metadata['source']}:{metadata['page']}:{index}:{digest}")
                metadatas.append(metadata)
            # Chroma's batch limit varies by version; bounded batches work across supported releases.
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
        query_embedding = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0].tolist()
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
