
import pika

from event_platform.core.config import settings


def create_rabbitmq_connection() -> pika.BlockingConnection:
    """
    Establish a connection to the RabbitMQ broker.

    The connection settings are loaded from the application configuration.
    The returned connection can be used to create channels, declare queues,
    publish messages and consume messages.
    """

    # Convert the configured RabbitMQ URL into Pika connection parameters.
    connection_parameters = pika.URLParameters(settings.RABBITMQ_URL)

    # Establish a connection to the RabbitMQ broker.
    connection = pika.BlockingConnection(connection_parameters)

    return connection
