import hashlib

from fastapi import Header, HTTPException, status

from app.config import settings


async def require_api_key(x_api_key: str = Header(...)) -> str:

    if x_api_key not in settings.allowed_keys:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key"
        )

    return hashlib.sha256(x_api_key.encode()).hexdigest()
