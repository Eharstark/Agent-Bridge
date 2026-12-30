from fastapi import APIRouter, Depends, HTTPException

from backend.auth.dependencies import get_current_owner
from backend.agents.schemas import (
    AgentRegistrationRequest,
    AgentRegistrationResponse,
    AgentVerificationResponse,
)
from backend.agents.service import register_agent, verify_agent

router = APIRouter(
    prefix="/api/v1/agents",
    tags=["Agent Ownership"],
)


@router.post(
    "/register",
    response_model=AgentRegistrationResponse,
)
async def register(
    request: AgentRegistrationRequest,
    owner: dict = Depends(get_current_owner),
):
    try:
        return register_agent(
            owner_id=owner["id"],
            endpoint_url=str(request.endpoint_url),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(
                status_code=409,
                detail="This endpoint is already registered.",
            )
        raise


@router.post(
    "/{agent_id}/verify",
    response_model=AgentVerificationResponse,
)
async def verify(
    agent_id: str,
    owner: dict = Depends(get_current_owner),
):
    try:
        return await verify_agent(
            agent_id=agent_id,
            owner_id=owner["id"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
