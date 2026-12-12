from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, ConfigDict


class EventCreate(BaseModel):
    event_type: str = Field(min_length=1)
    payload: dict[str, Any]


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    payload: dict[str, Any]
    created_at: datetime