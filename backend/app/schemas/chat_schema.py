from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    conversation_id: str = Field(min_length=1, max_length=128)


class SourceCitation(BaseModel):
    document: str
    section: str
    page: int = Field(ge=1)


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceCitation]
    grounded: bool


class ResetResponse(BaseModel):
    conversation_id: str
    cleared: bool
