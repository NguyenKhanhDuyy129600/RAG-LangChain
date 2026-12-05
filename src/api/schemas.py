from pydantic import BaseModel

class AskRequest(BaseModel):
    question: str
    session_id: str

class AskResponse(BaseModel):
    answer: str
    citations: list[int]
    cached: bool