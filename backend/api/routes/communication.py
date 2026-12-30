
from fastapi import APIRouter, HTTPException

from backend.communication.schemas import (
    AgentTaskRequest,
    AgentTaskResponse,
)
from backend.communication.service import AgentCommunicationService

router = APIRouter(
    prefix="/api/v1/communication",
    tags=["Agent Communication"],
)

communication_service = AgentCommunicationService()


@router.post(
    "/execute",
    response_model=AgentTaskResponse,
)
async def execute_agent_task(request: AgentTaskRequest):

    if not request.consent_granted:
        raise HTTPException(
            status_code=403,
            detail="Explicit consent is required for this demo task.",
        )

    try:
        return await communication_service.execute(request)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )
