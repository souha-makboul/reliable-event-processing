
# Import Mock to simulate the SQLAlchemy database session.
from unittest.mock import Mock

# Import the event service we want to test.
from event_platform.services.event_service import create_event

# Import the event request schema.
from event_platform.schemas.event import EventCreate


def test_create_event():
    # Create a mock database session.
    # No real PostgreSQL connection is required.
    mock_db = Mock()

    # Prepare a valid event request.
    event_data = EventCreate(
        event_type="order_created",
        payload={
            "order_id": 123,
            "customer": "Alice",
        },
    )

    # Execute the service function with the mock session.
    result = create_event(mock_db, event_data)

    # Verify that a new Event object was added to the session.
    mock_db.add.assert_called_once()

    # Retrieve the Event object passed to db.add().
    created_event = mock_db.add.call_args.args[0]

    # Verify that the event contains the expected information.
    assert created_event.event_type == "order_created"
    assert created_event.payload == {
        "order_id": 123,
        "customer": "Alice",
    }

    # Verify that the event starts with pending status.
    assert created_event.status == "pending"

    # Verify that the transaction was committed.
    mock_db.commit.assert_called_once()

    # Verify that SQLAlchemy refreshed the event.
    mock_db.refresh.assert_called_once_with(created_event)

    # Verify that the service returned the created event.
    assert result is created_event
