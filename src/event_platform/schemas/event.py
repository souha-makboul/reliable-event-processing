
# Import datetime for the event creation timestamp.
from datetime import datetime

# Import Any to support flexible JSON event payloads.
from typing import Any

# Import Pydantic tools for validation and ORM compatibility.
from pydantic import BaseModel, Field, ConfigDict


class EventCreate(BaseModel):
    # Require a non-empty event type.
    event_type: str = Field(min_length=1)

    # Accept a flexible JSON payload.
    payload: dict[str, Any]


class EventResponse(BaseModel):
    # Allow Pydantic to read attributes directly from SQLAlchemy objects.
    model_config = ConfigDict(from_attributes=True)

    # Unique event identifier.
    id: int

    # Type of event.
    event_type: str

    # Event payload.
    payload: dict[str, Any]

    # Current processing status.
    status: str

    # Timestamp indicating when the event was created.
    created_at: datetime
