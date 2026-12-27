import logging

from fastapi import APIRouter, HTTPException, Request, status

from app.llm_service import ABSTENTION
from app.schemas.chat_schema import ChatRequest, ChatResponse, ResetResponse, SourceCitation

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    services = request.app.state.services
    try:
        count = services["store"].ensure_indexed(services["settings"].data_path)
        if count == 0:
            return ChatResponse(answer=ABSTENTION, sources=[], grounded=False)

        history = services["llm"].history(payload.conversation_id)
        standalone_query = services["llm"].rewrite_follow_up(payload.question, history)
        matches = services["retriever"].retrieve(standalone_query)
        answer = services["llm"].answer(payload.question, matches, history)
        citations = []
        seen = set()
        for match in matches:
            metadata = match["metadata"]
            citation = (metadata.get("source", "unknown"), metadata.get("section", "General"), int(metadata.get("page", 1)))
            if citation not in seen:
                seen.add(citation)
                citations.append(SourceCitation(document=citation[0], section=citation[1], page=citation[2]))
        services["llm"].remember(payload.conversation_id, payload.question, answer)
        return ChatResponse(answer=answer, sources=citations, grounded=bool(matches))
    except RuntimeError as exc:
        logger.warning("Chat service unavailable: %s", exc)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The support assistant could not complete this request. Please try again.") from exc


@router.delete("/{conversation_id}", response_model=ResetResponse)
def reset_conversation(conversation_id: str, request: Request) -> ResetResponse:
    request.app.state.services["llm"].clear(conversation_id)
    return ResetResponse(conversation_id=conversation_id, cleared=True)
