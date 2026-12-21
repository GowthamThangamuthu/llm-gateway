import base64
from datetime import datetime
from uuid import UUID


def encode_cursor(created_at: datetime, record_id: UUID) -> str:
    cursor_data = f"{created_at.isoformat()}|{record_id}"

    encoded = base64.urlsafe_b64encode(cursor_data.encode("utf-8"))

    return encoded.decode("utf-8").rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        # Restore Base64 padding.
        padding = "=" * (-len(cursor) % 4)

        decoded = base64.urlsafe_b64decode(cursor + padding).decode("utf-8")

        created_at_str, record_id_str = decoded.split("|", maxsplit=1)

        created_at = datetime.fromisoformat(created_at_str)
        record_id = UUID(record_id_str)

        if created_at.tzinfo is None or created_at.utcoffset() is None:
            raise ValueError("Cursor timestamp must include a timezone")

        return created_at, record_id

    except (ValueError, UnicodeDecodeError, base64.binascii.Error) as exc:
        raise ValueError("Invalid pagination cursor") from exc
