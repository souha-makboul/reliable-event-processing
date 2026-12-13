# Import FastAPI tools for defining routes, dependencies and query parameters.
from fastapi import APIRouter, Depends, Query, status

# Import SQLAlchemy's Session type for database access.
from sqlalchemy.orm import Session

# Import the database dependency.
from event_platform.db.session import get_db

# Import the request and response schemas.
from event_platform.schemas.event import EventCreate, EventResponse

# Import the service functions that contain the database logic.
from event_platform.services.event_service import create_event, get_events


# Create a router to group our event endpoints.
router = APIRouter()


@router.post(
    "/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event_endpoint(
    event: EventCreate,
    db: Session = Depends(get_db),
):
    # Delegate event creation to the service layer.
    return create_event(db, event)


@router.get(
    "/events",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
def get_events_endpoint(
    # skip controls how many records to ignore before returning results.
    skip: int = Query(default=0, ge=0),

    # limit controls the maximum number of records returned.
    limit: int = Query(default=100, ge=1, le=500),

    # FastAPI creates and manages the database session for this request.
    db: Session = Depends(get_db),
):
    # Delegate retrieval and pagination to the service layer.
    return get_events(db, skip=skip, limit=limit)