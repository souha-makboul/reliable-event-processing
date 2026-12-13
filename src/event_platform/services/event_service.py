
# Import SQLAlchemy's Session type.
from sqlalchemy.orm import Session

# Import the Event database model.
from event_platform.models.event import Event

# Import the schema used to validate incoming event data.
from event_platform.schemas.event import EventCreate


def create_event(db: Session, event_data: EventCreate) -> Event:
    # Create a new event with its initial processing status.
    db_event = Event(
        event_type=event_data.event_type,
        payload=event_data.payload,
        status="pending",
    )

    try:
        # Add the new event to the current database session.
        db.add(db_event)

        # Commit the transaction to persist the event.
        db.commit()

        # Refresh the object with the values stored by the database.
        db.refresh(db_event)

        # Return the newly created event.
        return db_event

    except Exception:
        # Roll back the transaction if a database operation fails.
        db.rollback()

        # Re-raise the original exception.
        raise


def get_events(
    db: Session,
    skip: int = 0,
    limit: int = 100
) -> list[Event]:
    # Start a query for all Event records.
    query = db.query(Event)

    # Order events by ID to ensure consistent pagination.
    query = query.order_by(Event.id.asc())

    # Skip the requested number of records and limit the result size.
    events = query.offset(skip).limit(limit).all()

    # Return the retrieved events.
    return events
