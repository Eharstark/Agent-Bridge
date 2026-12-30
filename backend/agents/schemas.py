from pydantic import BaseModel, Field, HttpUrl


class AgentRegistrationRequest(BaseModel):
    endpoint_url: HttpUrl


class AgentRegistrationResponse(BaseModel):
    agent_id: str
    endpoint_url: str
    verification_status: str
    verification_file: str
    verification_token: str
    expires_at: str


class AgentVerificationResponse(BaseModel):
    agent_id: str
    verification_status: str
    message: str
