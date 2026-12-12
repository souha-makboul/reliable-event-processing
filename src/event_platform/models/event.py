
# Import SQLAlchemy column types and database functions.
from sqlalchemy import Column, Integer, String, DateTime, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func

# Import the shared SQLAlchemy declarative base.
from event_platform.db.base import Base


class Event(Base):
    # Define the PostgreSQL table associated with this model.
    __tablename__ = "events"

    # Unique identifier automatically generated for each event.
    id = Column(Integer, primary_key=True, index=True)

    # Type of event, for example "order_created".
    event_type = Column(String, nullable=False)

    # Flexible JSON structure containing the event data.
    payload = Column(JSONB, nullable=False)

    # Track the current processing state of the event.
    # Both defaults ensure new records start as pending,
    # whether inserted through SQLAlchemy or directly in PostgreSQL.
    status = Column(
        String(20),
        nullable=False,
        default="pending",
        server_default=text("'pending'")
    )

    # PostgreSQL automatically records when the event is created.
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
