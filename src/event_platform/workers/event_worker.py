
import json
import logging
import os
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial
from typing import Any

import pika

from event_platform.core.rabbitmq import create_rabbitmq_connection
from event_platform.messaging.publisher import EVENTS_QUEUE


# Configure logging to include the thread name.
# This helps us identify which thread processes each event.
logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s - %(levelname)s - "
        "[%(threadName)s] - %(message)s"
    ),
)

logger = logging.getLogger(__name__)


# Number of processing threads in this worker instance.
# The value can be changed through the WORKER_THREADS environment variable.
WORKER_THREADS = int(os.getenv("WORKER_THREADS", "2"))


def process_event(event: dict[str, Any]) -> None:
    """
    Process one event.

    This function runs inside a ThreadPoolExecutor thread,
    not inside the RabbitMQ connection's I/O thread.

    For now, it validates and logs the event.
    Later, we will add actual business operations here.
    """

    event_id = event.get("event_id")
    event_type = event.get("event_type")
    payload = event.get("payload")

    # Validate the message before processing it.
    if event_id is None:
        raise ValueError("Event message is missing event_id")

    if not event_type:
        raise ValueError("Event message is missing event_type")

    if not isinstance(payload, dict):
        raise ValueError("Event payload must be a dictionary")

    logger.info(
        "Processing event ID %s of type %s",
        event_id,
        event_type,
    )

    logger.info("Event payload: %s", payload)

    # Simulate a small amount of processing time so that
    # concurrent execution is easier to observe during testing.
    # This is temporary and will be removed when real processing is added.
    import time
    time.sleep(2)

    logger.info(
        "Successfully processed event ID %s",
        event_id,
    )


def acknowledge_message(
    channel: pika.adapters.blocking_connection.BlockingChannel,
    delivery_tag: int,
) -> None:
    """
    Acknowledge a successfully processed message.

    This function must execute in the RabbitMQ connection's I/O thread.
    """

    channel.basic_ack(delivery_tag=delivery_tag)

    logger.info(
        "Message %s acknowledged by RabbitMQ",
        delivery_tag,
    )


def reject_message(
    channel: pika.adapters.blocking_connection.BlockingChannel,
    delivery_tag: int,
) -> None:
    """
    Reject a failed message and return it to the queue.

    Requeueing is temporary. We will replace this with bounded retries
    and a dead-letter queue in the next reliability stage.
    """

    channel.basic_nack(
        delivery_tag=delivery_tag,
        requeue=True,
    )

    logger.warning(
        "Message %s rejected and requeued",
        delivery_tag,
    )


def on_processing_complete(
    future: Future,
    connection: pika.BlockingConnection,
    channel: pika.adapters.blocking_connection.BlockingChannel,
    delivery_tag: int,
) -> None:
    """
    Handle the result of a processing task.

    This callback executes when a ThreadPoolExecutor task finishes.
    Because it may execute outside the RabbitMQ I/O thread,
    it schedules the ACK or NACK using add_callback_threadsafe().
    """

    try:
        # Calling result() re-raises any exception from process_event().
        future.result()

        # Schedule the ACK in the RabbitMQ connection's I/O thread.
        connection.add_callback_threadsafe(
            partial(
                acknowledge_message,
                channel,
                delivery_tag,
            )
        )

    except Exception:
        logger.exception(
            "Processing failed for delivery tag %s",
            delivery_tag,
        )

        try:
            # Schedule the NACK in the RabbitMQ connection's I/O thread.
            connection.add_callback_threadsafe(
                partial(
                    reject_message,
                    channel,
                    delivery_tag,
                )
            )

        except pika.exceptions.ConnectionWrongStateError:
            logger.exception(
                "Could not reject message because the RabbitMQ "
                "connection is no longer open"
            )


def handle_message(
    channel: pika.adapters.blocking_connection.BlockingChannel,
    method: pika.spec.Basic.Deliver,
    properties: pika.BasicProperties,
    body: bytes,
    executor: ThreadPoolExecutor,
    connection: pika.BlockingConnection,
) -> None:
    """
    Receive a message from RabbitMQ and submit it to a processing thread.

    The RabbitMQ I/O thread remains free to receive deliveries and
    handle acknowledgements while processing happens in other threads.
    """

    try:
        # Decode the RabbitMQ message.
        message = json.loads(body.decode("utf-8"))

        # Submit the processing task to the thread pool.
        future = executor.submit(process_event, message)

        # Register a callback that handles success or failure.
        future.add_done_callback(
            partial(
                on_processing_complete,
                connection=connection,
                channel=channel,
                delivery_tag=method.delivery_tag,
            )
        )

        logger.info(
            "Message %s submitted for processing",
            method.delivery_tag,
        )

    except Exception:
        # If decoding or task submission fails, reject the message.
        logger.exception("Could not submit message for processing")

        channel.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=True,
        )


def start_worker() -> None:
    """
    Start one RabbitMQ worker instance with multiple processing threads.
    """

    if WORKER_THREADS < 1:
        raise ValueError("WORKER_THREADS must be at least 1")

    # Create a thread pool for concurrent event processing.
    executor = ThreadPoolExecutor(
        max_workers=WORKER_THREADS,
        thread_name_prefix="event-processor",
    )

    connection = None

    try:
        # Establish a RabbitMQ connection.
        connection = create_rabbitmq_connection()

        # Create a RabbitMQ communication channel.
        channel = connection.channel()

        # Ensure the durable queue exists.
        channel.queue_declare(
            queue=EVENTS_QUEUE,
            durable=True,
        )

        # Allow this consumer to have at most WORKER_THREADS
        # unacknowledged messages at once.
        channel.basic_qos(
            prefetch_count=WORKER_THREADS,
        )

        # Register the consumer.
        # The lambda passes the executor and connection to the callback.
        channel.basic_consume(
            queue=EVENTS_QUEUE,
            on_message_callback=lambda ch, method, properties, body: (
                handle_message(
                    ch,
                    method,
                    properties,
                    body,
                    executor,
                    connection,
                )
            ),
            auto_ack=False,
        )

        logger.info("Worker instance started")
        logger.info("Listening on queue: %s", EVENTS_QUEUE)
        logger.info("Processing threads: %s", WORKER_THREADS)

        # Keep the RabbitMQ I/O loop running.
        channel.start_consuming()

    finally:
        logger.info("Shutting down worker")

        # Wait for submitted processing tasks to finish.
        executor.shutdown(wait=True)

        # Close the RabbitMQ connection.
        if connection is not None and connection.is_open:
            connection.close()

        logger.info("Worker stopped")


if __name__ == "__main__":
    try:
        start_worker()

    except KeyboardInterrupt:
        logger.info("Worker interrupted by user")
