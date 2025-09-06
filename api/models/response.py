from typing import List, Optional
from pydantic import BaseModel

class ScoreItem(BaseModel):
    disease: str
    score: int
    matched: int
    total: int
    level: str
    plant: str
    cause: Optional[str] = ""
    treatment: Optional[List[str]] = []


class DiagnoseResponse(BaseModel):
    results: List[ScoreItem]
    top: List[ScoreItem]
