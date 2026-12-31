from pydantic import BaseModel


class RetrievalResult(BaseModel):
    id: str
    content: str
    score: float
    metadata: dict[str, object] = {}
