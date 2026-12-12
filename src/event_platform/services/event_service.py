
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
        status="pending",  # Every newly received event starts as pending.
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

        # Re-raise the original exception so the caller can handle it.
        raise
