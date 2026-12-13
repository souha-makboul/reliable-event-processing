
# Mock allows us to simulate database interactions and external services.
from unittest.mock import Mock

# Import the event service module so we can replace its publisher dependency.
import event_platform.services.event_service as event_service

# Import the Event model to create properly typed test objects.
from event_platform.models.event import Event

# Import the request schema used to create events.
from event_platform.schemas.event import EventCreate

# Import the service functions being tested.
from event_platform.services.event_service import create_event, get_events


def test_create_event(monkeypatch):
    # Create a mock database session.
    # This means the test does not need a real PostgreSQL connection.
    mock_db = Mock()

    # Create a mock publisher to prevent a real RabbitMQ connection.
    mock_publisher = Mock()

    # Replace the real publisher used by event_service with our mock.
    monkeypatch.setattr(event_service, "publish_event", mock_publisher)

    # Prepare a valid event creation request.
    event_data = EventCreate(
        event_type="order_created",
        payload={
            "order_id": 123,
            "customer": "Alice",
        },
    )

    # Execute the service function.
    result = create_event(mock_db, event_data)

    # Verify that the event was added to the database session.
    mock_db.add.assert_called_once()

    # Retrieve the Event object passed to db.add().
    created_event = mock_db.add.call_args.args[0]

    # Verify that the event contains the expected information.
    assert created_event.event_type == "order_created"
    assert created_event.payload == {
        "order_id": 123,
        "customer": "Alice",
    }

    # Verify that newly created events start with pending status.
    assert created_event.status == "pending"

    # Verify that the database transaction was committed.
    mock_db.commit.assert_called_once()

    # Verify that SQLAlchemy refreshed the created event.
    mock_db.refresh.assert_called_once_with(created_event)

    # Verify that the publisher received the saved event.
    mock_publisher.assert_called_once_with(created_event)

    # Verify that the service returned the created event.
    assert result is created_event


def test_create_event_does_not_publish_when_database_commit_fails(monkeypatch):
    # Create a mock database session.
    mock_db = Mock()

    # Simulate a database commit failure.
    mock_db.commit.side_effect = Exception("Database commit failed")

    # Create a mock publisher.
    mock_publisher = Mock()

    # Replace the real publisher with our mock.
    monkeypatch.setattr(event_service, "publish_event", mock_publisher)

    # Prepare a valid event creation request.
    event_data = EventCreate(
        event_type="order_created",
        payload={"order_id": 123},
    )

    # Verify that the database exception is propagated.
    try:
        create_event(mock_db, event_data)
        assert False, "Expected the database exception to be raised"

    except Exception as error:
        assert str(error) == "Database commit failed"

    # Verify that the database transaction was rolled back.
    mock_db.rollback.assert_called_once()

    # Verify that RabbitMQ publishing was never attempted.
    mock_publisher.assert_not_called()


def test_get_events():
    # Create a mock database session.
    # No real PostgreSQL connection is required.
    mock_db = Mock()

    # Create two real SQLAlchemy Event objects for testing.
    event_one = Event(
        id=1,
        event_type="order_created",
        payload={"order_id": 123},
        status="pending",
    )

    event_two = Event(
        id=2,
        event_type="payment_received",
        payload={"payment_id": 456},
        status="pending",
    )

    # Configure the mocked SQLAlchemy query.
    mock_query = mock_db.query.return_value
    mock_query.order_by.return_value = mock_query
    mock_query.offset.return_value = mock_query
    mock_query.limit.return_value = mock_query

    # Simulate the database returning two events.
    mock_query.all.return_value = [event_one, event_two]

    # Execute the event retrieval service.
    result = get_events(mock_db, skip=0, limit=100)

    # Verify that the service queried the Event model.
    mock_db.query.assert_called_once_with(Event)

    # Verify that ordering was applied.
    mock_query.order_by.assert_called_once()

    # Retrieve the SQLAlchemy ordering expression.
    ordering_expression = mock_query.order_by.call_args.args[0]

    # Verify that the expression orders by the Event ID column.
    assert ordering_expression.element.name == "id"

    # Verify that the ordering direction is ascending.
    assert ordering_expression.modifier.__name__ == "asc_op"

    # Verify that pagination parameters were applied.
    mock_query.offset.assert_called_once_with(0)
    mock_query.limit.assert_called_once_with(100)

    # Verify that both expected events were returned.
    assert len(result) == 2
    assert getattr(result[0], "event_type") == "order_created"
    assert getattr(result[1], "event_type") == "payment_received"
