from datetime import datetime, timezone
from uuid import UUID

import pytest

from app.utils.cursor import encode_cursor, decode_cursor


def test_encode_and_decode_cursor():
    created_at = datetime(
        2026,
        12,
        20,
        10,
        30,
        0,
        tzinfo=timezone.utc,
    )

    record_id = UUID("00000000-0000-0000-0000-000000000001")

    cursor = encode_cursor(created_at, record_id)

    decoded_created_at, decoded_record_id = decode_cursor(cursor)

    assert decoded_created_at == created_at
    assert decoded_record_id == record_id


def test_decode_invalid_cursor():
    with pytest.raises(ValueError, match="Invalid pagination cursor"):
        decode_cursor("invalid-cursor")
