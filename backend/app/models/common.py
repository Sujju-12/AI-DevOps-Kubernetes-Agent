from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str = "ai-kubernetes-agent"
