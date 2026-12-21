from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_api_key
from app.db import get_session
from app.repositories.request_history_repository import get_request_history
from app.schemas import RequestHistoryItem, RequestHistoryResponse
from app.utils.cursor import decode_cursor, encode_cursor

router = APIRouter()


@router.get("/requests", response_model=RequestHistoryResponse)
async def get_requests(
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = Query(default=None),
    api_key_hash: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
):
    before_created_at = None
    before_id = None

    if cursor is not None:
        try:
            before_created_at, before_id = decode_cursor(cursor)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid pagination cursor",
            )

    records, has_more = await get_request_history(
        session=session,
        api_key_hash=api_key_hash,
        limit=limit,
        before_created_at=before_created_at,
        before_id=before_id,
    )

    items = [RequestHistoryItem.model_validate(record) for record in records]

    next_cursor = None

    if has_more and records:
        last_record = records[-1]
        created_at = last_record.created_at

        # SQLite may return timezone-naive timestamps.
        # Our application stores timestamps in UTC.
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        next_cursor = encode_cursor(
            created_at=created_at,
            record_id=last_record.id,
        )

    return RequestHistoryResponse(
        items=items,
        next_cursor=next_cursor,
    )
