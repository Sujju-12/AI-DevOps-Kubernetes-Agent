from pydantic import BaseModel, Field


class InvestigationRequest(BaseModel):
    context_name: str = Field(min_length=1, max_length=256)
    namespace: str | None = Field(default=None, max_length=256)


class Diagnosis(BaseModel):
    root_cause: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    evidence: list[str] = Field(default_factory=list)
    recommended_fix: str = Field(min_length=1)
    suggested_commands: list[str] = Field(default_factory=list)
    confidence: int = Field(ge=0, le=100)
    limitations: list[str] = Field(default_factory=list)


class InvestigationResponse(BaseModel):
    status: str
    cluster: str
    namespace: str | None
    evidence: dict
    diagnosis: Diagnosis | None = None
