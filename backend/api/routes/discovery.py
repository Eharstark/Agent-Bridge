from fastapi import APIRouter, HTTPException

from backend.discovery.schemas import (
    AgentDiscoveryRequest,
    AgentDiscoveryResponse,
)
from backend.discovery.service import AgentDiscoveryService

router = APIRouter(
    prefix="/api/v1/discovery",
    tags=["Agent Discovery"],
)

discovery_service = AgentDiscoveryService()


@router.post("/scan", response_model=AgentDiscoveryResponse)
async def scan_agent(request: AgentDiscoveryRequest):

    try:
        result = await discovery_service.discover(request)
        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )
