
import json

import pika
from sqlalchemy.orm import Session

from event_platform.core.rabbitmq import create_rabbitmq_connection
from event_platform.models.event import Event


# Name of the queue that will receive our application events.
EVENTS_QUEUE = "events_queue"


def publish_event(event: Event) -> None:
    """
    Publish a saved database event to RabbitMQ.

    This function:
    1. Converts the database event into a JSON message.
    2. Establishes a connection to RabbitMQ.
    3. Declares a durable queue.
    4. Enables publisher confirmations.
    5. Publishes a persistent message to the queue.
    """

    # Build a message containing the important event information.
    # We serialize the event instead of sending the SQLAlchemy object itself.
    message = {
        "event_id": event.id,
        "event_type": event.event_type,
        "payload": event.payload,
        "status": event.status,
        "created_at": (
            event.created_at.isoformat()
            if event.created_at is not None
            else None
        ),
    }

    # Convert the Python dictionary into a JSON string.
    # RabbitMQ transports bytes, so we encode the JSON string afterward.
    message_body = json.dumps(message).encode("utf-8")

    # Open a connection to our RabbitMQ broker.
    connection = create_rabbitmq_connection()

    try:
        # A channel is a communication session inside a RabbitMQ connection.
        channel = connection.channel()

        # Declare a durable queue.
        # If the queue already exists with the same configuration,
        # RabbitMQ simply confirms its existence.
        channel.queue_declare(
            queue=EVENTS_QUEUE,
            durable=True,
        )

        # Enable publisher confirmations.
        # RabbitMQ will acknowledge messages that it accepts.
        channel.confirm_delivery()

        # Publish the message through the default exchange.
        # The routing key is the destination queue name.
        channel.basic_publish(
            exchange="",
            routing_key=EVENTS_QUEUE,
            body=message_body,
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
                message_id=str(event.id),
            ),
            mandatory=True,
        )

    finally:
        # Always close the connection, even if publishing raises an error.
        if connection.is_open:
            connection.close()
