from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str
    previous_response_id: str | None = None


class ChatResponse(BaseModel):
    response_id: str
    answer: str
