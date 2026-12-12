from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from event_platform.db.session import get_db
from event_platform.schemas.event import EventCreate, EventResponse
from event_platform.services.event_service import create_event

router = APIRouter()


@router.post(
    "/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED
)
def create_event_endpoint(
    event: EventCreate,
    db: Session = Depends(get_db)
):
    return create_event(db, event)