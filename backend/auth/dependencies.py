import secrets

from fastapi import Header, HTTPException, status

from backend.auth.service import authenticate_owner


async def get_current_owner(
    x_api_key: str | None = Header(default=None, alias="X-API-Key")
):
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is required.",
        )

    owner = authenticate_owner(x_api_key)

    if owner is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
        )

    return owner
