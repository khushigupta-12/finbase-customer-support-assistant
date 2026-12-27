from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.llm_service import LLMService
from app.retriever import Retriever
from app.routes.chat import router as chat_router
from app.vector_store import VectorStore


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    store = VectorStore(settings.vector_store_path, settings.embedding_model)
    app.state.services = {
        "settings": settings,
        "store": store,
        "retriever": Retriever(store, settings.retrieval_top_k, settings.retrieval_max_distance),
        "llm": LLMService(settings.gemini_api_key, settings.gemini_model, settings.conversation_turns),
    }
    yield


app = FastAPI(
    title="FinBase AI Customer Support Assistant",
    version="1.0.0",
    description="Grounded customer support answers over FinBase financial product documents.",
    lifespan=lifespan,
)
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)
app.include_router(chat_router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
