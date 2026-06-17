"""Cursor-based pagination utilities."""

import base64
import json
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class CursorPage(BaseModel, Generic[T]):
    """Paginated response with cursor navigation."""

    items: list[T]
    next_cursor: str | None = None
    has_more: bool = False
    total: int | None = Field(default=None, description="Total count if available")


def encode_cursor(data: dict) -> str:
    payload = json.dumps(data, default=str)
    return base64.urlsafe_b64encode(payload.encode()).decode()


def decode_cursor(cursor: str) -> dict:
    try:
        payload = base64.urlsafe_b64decode(cursor.encode()).decode()
        return json.loads(payload)
    except (ValueError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid cursor") from exc
