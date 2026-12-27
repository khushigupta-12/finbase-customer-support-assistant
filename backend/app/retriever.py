from app.vector_store import VectorStore


class Retriever:
    def __init__(self, store: VectorStore, top_k: int = 4, max_distance: float = 0.75):
        self.store = store
        self.top_k = top_k
        self.max_distance = max_distance

    def retrieve(self, query: str) -> list[dict]:
        return [
            match for match in self.store.search(query, top_k=self.top_k)
            if match["distance"] <= self.max_distance
        ]
