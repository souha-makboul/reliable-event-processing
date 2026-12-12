from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from event_platform.db.session import get_db
from event_platform.schemas.event import EventCreate
from event_platform.services.event_service import create_event

router = APIRouter()


@router.post("/events", status_code=status.HTTP_201_CREATED)
def create_event_endpoint(
    event: EventCreate,
    db: Session = Depends(get_db)
):
    created_event = create_event(db, event)

    return {
        "message": "Event created successfully",
        "event": {
            "id": created_event.id,
            "event_type": created_event.event_type,
            "payload": created_event.payload,
            "created_at": created_event.created_at
        }
    }