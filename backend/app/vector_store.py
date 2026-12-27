import math
import re
from collections import Counter
from pathlib import Path
from threading import Lock

from app.chunking import chunk_pages
from app.document_loader import load_pdf_pages

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class VectorStore:
    def __init__(self, path: Path, model_name: str = "tfidf"):
        path.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.model_name = model_name
        self._index_lock = Lock()
        self._documents: list[dict] = []
        self._idf: dict[str, float] = {}
        self._vectors: list[dict[str, float]] = []

    @property
    def count(self) -> int:
        return len(self._documents)

    def _build_vector(self, tokens: list[str]) -> dict[str, float]:
        if not tokens:
            return {}
        counts = Counter(tokens)
        total = len(tokens)
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for term, freq in counts.items():
            idf = self._idf.get(term)
            if idf is None:
                continue
            weight = (freq / total) * idf
            vec[term] = weight
            norm_sq += weight * weight
        if norm_sq == 0.0:
            return {}
        norm = math.sqrt(norm_sq)
        return {term: w / norm for term, w in vec.items()}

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

            tokenized_docs = [_tokenize(item["text"]) for item in chunks]
            num_docs = len(tokenized_docs)
            doc_freq: Counter[str] = Counter()
            for tokens in tokenized_docs:
                doc_freq.update(set(tokens))

            self._idf = {
                term: math.log((1 + num_docs) / (1 + df)) + 1.0
                for term, df in doc_freq.items()
            }
            self._vectors = [self._build_vector(tokens) for tokens in tokenized_docs]
            self._documents = chunks
            return self.count

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        if not self.count:
            return []
        q_vec = self._build_vector(_tokenize(query))
        if not q_vec:
            return []

        scored: list[tuple[float, int]] = []
        for idx, doc_vec in enumerate(self._vectors):
            sim = sum(weight * doc_vec.get(term, 0.0) for term, weight in q_vec.items())
            distance = max(0.0, 1.0 - sim)
            scored.append((distance, idx))

        scored.sort(key=lambda item: item[0])
        matches = []
        for distance, idx in scored[: min(top_k, self.count)]:
            chunk = self._documents[idx]
            matches.append(
                {
                    "text": chunk["text"],
                    "metadata": chunk["metadata"],
                    "distance": float(distance),
                }
            )
        return matches