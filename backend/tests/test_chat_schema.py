import pytest
from pydantic import ValidationError

from app.schemas.chat_schema import ChatRequest, ChatResponse, SourceCitation


def test_chat_request_requires_nonempty_question_and_conversation_id():
    request = ChatRequest(question="What is UPI?", conversation_id="demo-1")
    assert request.question == "What is UPI?"
    with pytest.raises(ValidationError):
        ChatRequest(question="", conversation_id="demo-1")


def test_response_citation_shape():
    response = ChatResponse(
        answer="See policy details.",
        sources=[SourceCitation(document="sample_2.pdf", section="UPI", page=2)],
        grounded=True,
    )
    assert response.sources[0].page == 2
