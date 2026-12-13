
import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

API_URL = "http://127.0.0.1:8000"
RABBITMQ_URL = "http://localhost:15672"

RABBITMQ_USERNAME = "event_user"
RABBITMQ_PASSWORD = "event_password"

MAIN_QUEUE = "events_queue"
RETRY_QUEUE = "events_retry_queue"
DLQ = "events_dead_letter_queue"

MAX_RETRIES = 3
RETRY_DELAY_MS = 5000

TIMEOUT_SECONDS = 100
POLL_INTERVAL_SECONDS = 2

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKER_LOG = PROJECT_ROOT / "retry_dlq_worker.log"


# ---------------------------------------------------------
# HTTP HELPERS
# ---------------------------------------------------------

def http_request(
    url,
    method="GET",
    data=None,
    username=None,
    password=None,
):
    """Send an HTTP request and decode its JSON response."""

    body = None

    if data is not None:
        body = json.dumps(data).encode("utf-8")

    request = Request(
        url,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"},
    )

    if username is not None:
        credentials = f"{username}:{password}".encode("utf-8")
        encoded_credentials = base64.b64encode(
            credentials
        ).decode("ascii")

        request.add_header(
            "Authorization",
            f"Basic {encoded_credentials}",
        )

    with urlopen(request, timeout=10) as response:
        response_body = response.read().decode("utf-8")

        if not response_body:
            return None

        return json.loads(response_body)


def api_request(path, method="GET", data=None):
    """Send a request to the FastAPI application."""

    return http_request(
        f"{API_URL}{path}",
        method=method,
        data=data,
    )


def management_request(path, method="GET", data=None):
    """Send an authenticated request to RabbitMQ Management."""

    return http_request(
        f"{RABBITMQ_URL}{path}",
        method=method,
        data=data,
        username=RABBITMQ_USERNAME,
        password=RABBITMQ_PASSWORD,
    )


# ---------------------------------------------------------
# RABBITMQ MONITORING
# ---------------------------------------------------------

def get_queue_details(queue_name):
    """Retrieve queue information from RabbitMQ."""

    return management_request(
        f"/api/queues/%2F/{queue_name}"
    )


def print_queue_status():
    """Display the current state of the three queues."""

    print("\nRabbitMQ queue status:")

    for queue_name in (MAIN_QUEUE, RETRY_QUEUE, DLQ):
        try:
            details = get_queue_details(queue_name)

            print(
                f"  {queue_name}: "
                f"Ready={details.get('messages_ready', 0)}, "
                f"Unacked={details.get('messages_unacknowledged', 0)}, "
                f"Total={details.get('messages', 0)}, "
                f"Consumers={details.get('consumers', 0)}"
            )

        except Exception as error:
            print(
                f"  {queue_name}: "
                f"could not retrieve information ({error})"
            )


def wait_for_consumer(worker_process):
    """Wait until our dedicated worker subscribes to the main queue."""

    print("\nWaiting for the worker to connect...")

    deadline = time.time() + 30

    while time.time() < deadline:
        if worker_process.poll() is not None:
            raise RuntimeError(
                "The worker stopped unexpectedly. "
                f"Check {WORKER_LOG}."
            )

        details = get_queue_details(MAIN_QUEUE)

        if details.get("consumers", 0) > 0:
            print("Worker connected to events_queue.")
            return

        time.sleep(1)

    raise TimeoutError(
        "The worker did not subscribe to events_queue."
    )


# ---------------------------------------------------------
# WORKER PROCESS MANAGEMENT
# ---------------------------------------------------------

def start_worker():
    """Start a normal worker without test-specific failure settings."""

    environment = os.environ.copy()

    source_directory = str(PROJECT_ROOT / "src")
    existing_pythonpath = environment.get("PYTHONPATH", "")

    environment["PYTHONPATH"] = (
        source_directory
        if not existing_pythonpath
        else source_directory + os.pathsep + existing_pythonpath
    )

    # Remove any old test-only setting inherited from the shell.
    environment.pop("ENABLE_FAILURE_TESTS", None)

    environment["WORKER_THREADS"] = "2"
    environment["MAX_RETRIES"] = str(MAX_RETRIES)
    environment["RETRY_DELAY_MS"] = str(RETRY_DELAY_MS)

    print("\nStarting the normal event worker...")
    print("No test-specific failure environment variable is used.")
    print(f"Worker log: {WORKER_LOG}")

    log_file = open(
        WORKER_LOG,
        "w",
        encoding="utf-8",
    )

    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "event_platform.workers.event_worker",
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )

    process.log_file = log_file

    return process


def stop_worker(process):
    """Stop the worker process and close its log file."""

    if process is None:
        return

    if process.poll() is None:
        print("\nStopping the test worker...")
        process.terminate()

        try:
            process.wait(timeout=10)

        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)

    if hasattr(process, "log_file"):
        process.log_file.close()


# ---------------------------------------------------------
# FASTAPI EVENT SUBMISSION
# ---------------------------------------------------------

def submit_invalid_event():
    """
    Submit a new event through FastAPI.

    The empty dictionary passes the current API schema, which
    accepts dictionary payloads. The worker rejects empty
    payloads during processing.
    """

    event_data = {
        "event_type": "test.retry",
        "payload": {},
    }

    print("\nSubmitting an event through FastAPI...")
    print("Request body:")
    print(json.dumps(event_data, indent=2))

    response = api_request(
        "/events",
        method="POST",
        data=event_data,
    )

    event_id = response.get("id")

    if event_id is None:
        raise RuntimeError(
            f"FastAPI response did not contain an event ID: {response}"
        )

    print(f"\nFastAPI created event ID: {event_id}")
    print(f"API response: {json.dumps(response, indent=2)}")

    return event_id


# ---------------------------------------------------------
# DEAD-LETTER QUEUE INSPECTION
# ---------------------------------------------------------

def find_event_in_dlq(expected_event_id):
    """
    Inspect DLQ messages without permanently consuming them.

    ack_requeue_true returns inspected messages to the queue.
    We compare the event_id in the message body so older
    messages cannot be mistaken for our new test event.
    """

    response = management_request(
        f"/api/queues/%2F/{DLQ}/get",
        method="POST",
        data={
            "count": 100,
            "ackmode": "ack_requeue_true",
            "encoding": "auto",
            "truncate": 50000,
        },
    )

    if not isinstance(response, list):
        return None

    for message in response:
        payload = message.get("payload")

        if isinstance(payload, str):
            try:
                payload = json.loads(payload)

            except json.JSONDecodeError:
                continue

        if not isinstance(payload, dict):
            continue

        if str(payload.get("event_id")) != str(expected_event_id):
            continue

        properties = message.get("properties") or {}
        headers = properties.get("headers") or {}

        return {
            "payload": payload,
            "headers": headers,
            "routing_key": message.get("routing_key"),
            "message_id": properties.get("message_id"),
        }

    return None


def wait_for_dlq_event(event_id):
    """Wait until the exact event appears in the dead-letter queue."""

    print(f"\nTracking event {event_id} through RabbitMQ...")

    deadline = time.time() + TIMEOUT_SECONDS

    while time.time() < deadline:
        result = find_event_in_dlq(event_id)

        if result is not None:
            return result

        print(
            f"Event {event_id} has not reached the DLQ yet. "
            "Checking again..."
        )

        time.sleep(POLL_INTERVAL_SECONDS)

    return None


# ---------------------------------------------------------
# MAIN TEST
# ---------------------------------------------------------

def main():
    worker_process = None

    try:
        # 1. Check that FastAPI is accessible.
        health = api_request("/health")

        print("FastAPI is running:")
        print(health)

        # 2. Start a dedicated normal worker.
        worker_process = start_worker()

        # 3. Wait until it is consuming from RabbitMQ.
        wait_for_consumer(worker_process)

        # 4. Submit a new invalid event through FastAPI.
        event_id = submit_invalid_event()

        # 5. Track only this event in the DLQ.
        result = wait_for_dlq_event(event_id)

        # 6. Display queue counts.
        print_queue_status()

        if result is None:
            print("\nRETRY AND DLQ TEST FAILED")
            print(f"Event {event_id} was not found in the DLQ.")
            print(f"Inspect worker logs: {WORKER_LOG}")
            return False

        retry_count = result["headers"].get("x-retry-count")

        print("\nMatching DLQ message found!")
        print(f"Event ID: {event_id}")
        print(f"Message ID: {result['message_id']}")
        print(f"Retry count: {retry_count}")
        print(f"Payload: {json.dumps(result['payload'], indent=2)}")
        print(f"Headers: {json.dumps(result['headers'], indent=2)}")

        # 7. Confirm that all configured retries occurred.
        if str(retry_count) == str(MAX_RETRIES):
            print("\nRETRY AND DLQ TEST PASSED")
            print(
                f"Event {event_id} reached the DLQ "
                f"after {MAX_RETRIES} retries."
            )
            return True

        print("\nRETRY AND DLQ TEST NEEDS INVESTIGATION")
        print(
            f"Expected x-retry-count={MAX_RETRIES}, "
            f"but received {retry_count}."
        )
        print(f"Inspect worker logs: {WORKER_LOG}")

        return False

    except (HTTPError, URLError, TimeoutError, RuntimeError) as error:
        print(f"\nTEST ERROR: {error}")
        print_queue_status()
        return False

    except Exception as error:
        print(f"\nUNEXPECTED TEST ERROR: {error}")
        print_queue_status()
        raise

    finally:
        stop_worker(worker_process)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
