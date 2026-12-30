from fastapi import APIRouter, HTTPException

from backend.compatibility.schemas import CompatibilityRequest
from backend.compatibility.service import AgentCompatibilityService
from backend.discovery.schemas import AgentDiscoveryRequest
from backend.discovery.service import AgentDiscoveryService

router = APIRouter(
    prefix="/api/v1/compatibility",
    tags=["Agent Compatibility"],
)

discovery_service = AgentDiscoveryService()
compatibility_service = AgentCompatibilityService()


@router.post("/check")
async def check_compatibility(request: CompatibilityRequest):

    try:
        source = await discovery_service.discover(
            AgentDiscoveryRequest(url=request.source_agent_url)
        )

        target = await discovery_service.discover(
            AgentDiscoveryRequest(url=request.target_agent_url)
        )

        return compatibility_service.check_compatibility(
            source,
            target,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )
