
from sqlalchemy.orm import Session

from event_platform.models.event import Event
from event_platform.schemas.event import EventCreate
from event_platform.messaging.publisher import publish_event


def create_event(db: Session, event_data: EventCreate) -> Event:
    """
    Create an event in PostgreSQL and publish it to RabbitMQ.

    The database transaction is committed before publishing.
    This ensures that we only publish events that have been saved.
    """

    # Create a new SQLAlchemy event object from the validated request.
    db_event = Event(
        event_type=event_data.event_type,
        payload=event_data.payload,
        status="pending",
    )

    try:
        # Add the event to the current database session.
        db.add(db_event)

        # Commit the transaction so PostgreSQL permanently saves the event.
        db.commit()

        # Refresh the object to retrieve database-generated values,
        # such as its ID and creation timestamp.
        db.refresh(db_event)

    except Exception:
        # If database creation fails, roll back the transaction.
        db.rollback()
        raise

    # Publish the saved event to RabbitMQ after the database commit.
    # This operation is intentionally outside the database transaction.
    publish_event(db_event)

    # Return the event to the API endpoint.
    return db_event


def get_events(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[Event]:
    """
    Retrieve events from PostgreSQL with pagination.
    """

    # Start a query that retrieves Event records.
    query = db.query(Event)

    # Sort by ID to ensure consistent pagination.
    query = query.order_by(Event.id.asc())

    # Skip the requested records and retrieve at most limit records.
    events = query.offset(skip).limit(limit).all()

    # Return the retrieved database records.
    return events
