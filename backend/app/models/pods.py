from pydantic import BaseModel
from typing import Any


class PodIssue(BaseModel):
    name: str
    namespace: str
    phase: str
    status: str
    ready: str
    restart_count: int
    healthy: bool
    issues: list[str]


class PodInspection(BaseModel):
    status: str
    cluster: str
    namespace_filter: str | None
    total_pods: int
    healthy_pods: int
    unhealthy_pods: int
    pods: list[PodIssue]
