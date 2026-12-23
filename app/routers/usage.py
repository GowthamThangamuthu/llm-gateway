import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_api_key
from app.db import get_session
from app.repositories.usage_repository import get_usage_summary

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/usage")
async def usage(
    days: int = Query(default=7, ge=1, le=90),
    api_key_hash: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),  # noqa: B008
):
    try:
        return await get_usage_summary(
            session=session,
            api_key_hash=api_key_hash,
            days=days,
        )

    except (SQLAlchemyError, OSError) as exc:
        logger.exception("Database error while retrieving usage summary")

        raise HTTPException(
            status_code=503,
            detail="Database temporarily unavailable",
        ) from exc
