
from pydantic import BaseModel, Field, HttpUrl


class AgentTaskRequest(BaseModel):
    research_agent_url: HttpUrl
    summarizer_agent_url: HttpUrl
    topic: str = Field(min_length=3, max_length=500)
    consent_granted: bool = False


class AgentTaskResponse(BaseModel):
    topic: str
    research: str
    summary: str
    status: str
    research_agent: str
    summarization_agent: str
