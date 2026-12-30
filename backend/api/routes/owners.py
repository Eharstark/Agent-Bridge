from fastapi import Depends
from backend.auth.dependencies import get_current_owner
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr

from backend.auth.service import register_owner

router = APIRouter(
    prefix="/api/v1/owners",
    tags=["Owner Authentication"],
)


class OwnerRegistrationRequest(BaseModel):
    email: EmailStr


@router.post("/register")
async def register(request: OwnerRegistrationRequest):
    try:
        return register_owner(str(request.email))
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

@router.get("/me")
async def get_owner_profile(
    owner: dict = Depends(get_current_owner)
):
    return {
        "authenticated": True,
        "owner": owner
    }
