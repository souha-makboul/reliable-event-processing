from sqlalchemy.orm import Session

from event_platform.models.event import Event
from event_platform.schemas.event import EventCreate


def create_event(db: Session, event_data: EventCreate) -> Event:
    db_event = Event(
        event_type=event_data.event_type,
        payload=event_data.payload
    )

    try:
        db.add(db_event)
        db.commit()
        db.refresh(db_event)

        return db_event

    except Exception:
        db.rollback()
        raise