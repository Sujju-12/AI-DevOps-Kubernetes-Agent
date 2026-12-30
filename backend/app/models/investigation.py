from pydantic import BaseModel, Field


class InvestigationRequest(BaseModel):
    context_name: str = Field(min_length=1, max_length=256)
    namespace: str | None = None


class Diagnosis(BaseModel):
    root_cause: str
    explanation: str
    evidence: list[str]
    recommended_fix: str
    suggested_commands: list[str]
    confidence: int = Field(ge=0, le=100)
    limitations: list[str] = []


class InvestigationResponse(BaseModel):
    status: str
    cluster: str
    namespace: str | None
    evidence: dict
    diagnosis: Diagnosis | None = None
