from pydantic import BaseModel


# Practice stub — canonical schema sống trong pipeline/generator.py
class RagAnswer(BaseModel):
    answer: str
    citations: list[int]
