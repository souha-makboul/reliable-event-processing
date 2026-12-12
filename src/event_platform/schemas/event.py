from typing import Any
from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    event_type: str = Field(min_length=1)
    payload: dict[str, Any]