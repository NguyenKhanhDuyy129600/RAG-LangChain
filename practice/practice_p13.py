from pydantic import BaseModel


class ClinicReply(BaseModel):
    answer: str
    confidence_score: float

test = ClinicReply(answer="Hello", confidence_score=.1)


print(test)