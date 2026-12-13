
from sqlalchemy import Column, Integer, DateTime
from sqlalchemy.sql import func

from event_platform.db.base import Base


class ProcessedEvent(Base):
    """
    Store the IDs of events that have completed processing.

    The event_id primary key guarantees that an event can only
    have one processing record.
    """

    __tablename__ = "processed_events"

    event_id = Column(
        Integer,
        primary_key=True,
        nullable=False,
    )

    processed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
