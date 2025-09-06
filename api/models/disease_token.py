from typing import Optional, List
from pydantic import BaseModel, Field, validator
from ..models.observation import Observation

class DiseaseToken(BaseModel):
    """مرجع لمرض إمّا بالرقم أو بالاسم."""
    id: Optional[int] = Field(None, description="رقم المرض إن وُجد")
    name: Optional[str] = Field(None, description="اسم المرض الكامل أو الجزئي")

    @validator("name")
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v

    
# --------- نقاط تكامل مباشرة مع CNN (مصوفة IDs) ---------

class CNNIds(BaseModel):
    ids: List[int]
    max_diseases: int = Field(3, ge=1, le=50)

class CNNDiagnoseRequest(BaseModel):
    ids: List[int]
    observations: List[Observation]
