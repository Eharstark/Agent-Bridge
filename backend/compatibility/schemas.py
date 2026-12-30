from pydantic import BaseModel, Field
from typing import Optional


class CompatibilityRequest(BaseModel):
    source_agent_url: str
    target_agent_url: str


class CompatibilityCheck(BaseModel):
    compatible: bool
    reason: str


class CompatibilityResponse(BaseModel):
    source_agent: str
    target_agent: str
    compatible: bool
    score: float = Field(ge=0, le=100)
    checks: list[CompatibilityCheck] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
