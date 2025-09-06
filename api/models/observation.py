from pydantic import BaseModel, Field

class Observation(BaseModel):
    symptom: str
    cf: int = Field(..., ge=0, le=100, description="درجة الثقة 0..100")
