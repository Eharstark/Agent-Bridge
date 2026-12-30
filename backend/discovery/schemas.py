from pydantic import BaseModel, HttpUrl, Field
from typing import Optional


class AgentDiscoveryRequest(BaseModel):
    url: HttpUrl


class AgentCapability(BaseModel):
    name: str
    description: Optional[str] = None


class AgentDiscoveryResponse(BaseModel):
    url: str
    discovered: bool
    agent_name: Optional[str] = None
    description: Optional[str] = None
    capabilities: list[AgentCapability] = Field(default_factory=list)
    metadata_source: Optional[str] = None
