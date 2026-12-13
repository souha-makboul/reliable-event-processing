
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
# PROJECT CONFIGURATION
# ---------------------------------------------------------

# Find the project root based on this script's location.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Location of the sample event records.
SAMPLE_EVENTS_FILE = PROJECT_ROOT / "tests" / "sample_events.json"

# FastAPI configuration.
API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
)

# RabbitMQ management API configuration.
RABBITMQ_MANAGEMENT_URL = os.getenv(
    "RABBITMQ_MANAGEMENT_URL",
    "http://localhost:15672",
)

RABBITMQ_USERNAME = os.getenv(
    "RABBITMQ_USERNAME",
    "event_user",
)

RABBITMQ_PASSWORD = os.getenv(
    "RABBITMQ_PASSWORD",
    "event_password",
)

QUEUE_NAME = "events_queue"

# Number of independent worker processes.
NUMBER_OF_WORKERS = 2

# Number of processing threads inside each worker.
THREADS_PER_WORKER = 2

# Maximum time to wait for workers and acknowledgements.
TIMEOUT_SECONDS = 60


# ---------------------------------------------------------
# HTTP HELPERS
# ---------------------------------------------------------

def make_request(
    url: str,
    method: str = "GET",
    data: dict | None = None,
    headers: dict | None = None,
    timeout: int = 5,
) -> dict:
    """
    Send an HTTP request and return the JSON response.

    This helper uses Python's standard library,
    so no additional HTTP package is required.
    """

    request_headers = headers or {}

    request_body = None

    if data is not None:
        request_body = json.dumps(data).encode("utf-8")
        request_headers["Content-Type"] = "application/json"

    request = Request(
        url=url,
        data=request_body,
        headers=request_headers,
        method=method,
    )

    with urlopen(request, timeout=timeout) as response:
        response_body = response.read().decode("utf-8")

        if not response_body:
            return {}

        return json.loads(response_body)


def get_rabbitmq_queue_information() -> dict:
    """
    Retrieve queue information from RabbitMQ's management API.
    """

    # RabbitMQ management API uses /%2F to identify
    # the default virtual host.
    queue_url = (
        f"{RABBITMQ_MANAGEMENT_URL}/api/queues/"
        f"%2F/{QUEUE_NAME}"
    )

    # Build HTTP Basic Authentication credentials.
    credentials = (
        f"{RABBITMQ_USERNAME}:{RABBITMQ_PASSWORD}"
    )

    encoded_credentials = base64.b64encode(
        credentials.encode("utf-8")
    ).decode("ascii")

    headers = {
        "Authorization": f"Basic {encoded_credentials}"
    }

    return make_request(
        url=queue_url,
        headers=headers,
    )


# ---------------------------------------------------------
# SERVICE CHECKS
# ---------------------------------------------------------

def check_fastapi() -> None:
    """
    Verify that the FastAPI application is running.
    """

    print("\nChecking FastAPI...")

    make_request(
        url=f"{API_BASE_URL}/health",
    )

    print("FastAPI is running.")


def wait_for_consumers(expected_consumers: int) -> dict:
    """
    Wait until RabbitMQ reports the expected number of consumers.
    """

    print(
        f"\nWaiting for {expected_consumers} RabbitMQ consumers..."
    )

    start_time = time.monotonic()

    while time.monotonic() - start_time < TIMEOUT_SECONDS:
        queue_info = get_rabbitmq_queue_information()

        consumer_count = queue_info.get("consumers", 0)

        print(
            f"Connected consumers: {consumer_count}",
            flush=True,
        )

        if consumer_count >= expected_consumers:
            print("Both workers are connected.")
            return queue_info

        time.sleep(2)

    raise TimeoutError(
        "The expected number of workers did not connect."
    )


# ---------------------------------------------------------
# WORKER MANAGEMENT
# ---------------------------------------------------------

def start_workers() -> list[subprocess.Popen]:
    """
    Start multiple independent worker processes.

    Each process creates its own ThreadPoolExecutor.
    """

    workers = []

    # Copy the current environment variables.
    worker_environment = os.environ.copy()

    # Add the src directory to Python's module search path.
    worker_environment["PYTHONPATH"] = str(
        PROJECT_ROOT / "src"
    )

    # Configure the number of threads per worker.
    worker_environment["WORKER_THREADS"] = str(
        THREADS_PER_WORKER
    )

    print("\nStarting worker instances...")

    for worker_number in range(1, NUMBER_OF_WORKERS + 1):

        print(f"Starting worker {worker_number}...")

        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "event_platform.workers.event_worker",
            ],
            cwd=PROJECT_ROOT,
            env=worker_environment,
        )

        workers.append(process)

    return workers


def stop_workers(workers: list[subprocess.Popen]) -> None:
    """
    Stop all worker processes started by this test.
    """

    print("\nStopping worker instances...")

    for process in workers:
        if process.poll() is None:
            process.terminate()

    for process in workers:
        try:
            process.wait(timeout=10)

        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    print("All test workers stopped.")


# ---------------------------------------------------------
# SAMPLE EVENT INSERTION
# ---------------------------------------------------------

def load_sample_events() -> list[dict]:
    """
    Read sample events from the JSON file.
    """

    if not SAMPLE_EVENTS_FILE.exists():
        raise FileNotFoundError(
            f"Sample event file not found: {SAMPLE_EVENTS_FILE}"
        )

    with SAMPLE_EVENTS_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:
        events = json.load(file)

    if not isinstance(events, list) or not events:
        raise ValueError(
            "The sample event file must contain a non-empty list."
        )

    return events


def publish_sample_events() -> int:
    """
    Submit every sample event to the FastAPI endpoint.

    FastAPI will save each event in PostgreSQL
    and publish it to RabbitMQ.
    """

    events = load_sample_events()

    print(f"\nLoaded {len(events)} sample events.")

    successfully_submitted = 0

    for event in events:

        response = make_request(
            url=f"{API_BASE_URL}/events",
            method="POST",
            data=event,
        )

        event_id = response.get("id")

        print(
            f"Submitted event ID {event_id}: "
            f"{event.get('event_type')}"
        )

        successfully_submitted += 1

    print(
        f"\nSuccessfully submitted "
        f"{successfully_submitted} events."
    )

    return successfully_submitted


# ---------------------------------------------------------
# ACKNOWLEDGEMENT MONITORING
# ---------------------------------------------------------

def get_acknowledgement_count(queue_info: dict) -> int:
    """
    Extract the cumulative consumer acknowledgement count.
    """

    message_stats = queue_info.get("message_stats", {})

    return message_stats.get("ack", 0)


def wait_for_acknowledgements(
    baseline_ack_count: int,
    expected_messages: int,
) -> None:
    """
    Wait until RabbitMQ reports acknowledgements
    for all newly submitted messages.
    """

    print("\nMonitoring RabbitMQ acknowledgements...")

    start_time = time.monotonic()

    while time.monotonic() - start_time < TIMEOUT_SECONDS:

        queue_info = get_rabbitmq_queue_information()

        current_ack_count = get_acknowledgement_count(
            queue_info
        )

        acknowledged_messages = (
            current_ack_count - baseline_ack_count
        )

        ready = queue_info.get("messages_ready", 0)
        unacked = queue_info.get(
            "messages_unacknowledged",
            0,
        )

        print(
            f"ACKs: {acknowledged_messages}/{expected_messages} | "
            f"Ready: {ready} | "
            f"Unacked: {unacked}",
            flush=True,
        )

        if acknowledged_messages >= expected_messages:
            print("\nAll submitted messages were acknowledged.")
            return

        time.sleep(2)

    raise TimeoutError(
        "Not all messages were acknowledged before the timeout."
    )


# ---------------------------------------------------------
# MAIN TEST
# ---------------------------------------------------------

def main() -> None:
    """
    Execute the complete concurrency integration test.
    """

    workers = []

    try:
        print("=" * 60)
        print("RABBITMQ CONCURRENCY INTEGRATION TEST")
        print("=" * 60)

        # Verify that FastAPI is available.
        check_fastapi()

        # Start two independent worker processes.
        workers = start_workers()

        # Wait until RabbitMQ sees both consumers.
        queue_info = wait_for_consumers(
            NUMBER_OF_WORKERS
        )

        # Capture the ACK count before publishing.
        # This allows us to count only acknowledgements
        # generated by this particular test run.
        baseline_ack_count = get_acknowledgement_count(
            queue_info
        )

        # Insert all sample events automatically.
        submitted_count = publish_sample_events()

        # Wait for RabbitMQ to confirm their acknowledgements.
        wait_for_acknowledgements(
            baseline_ack_count=baseline_ack_count,
            expected_messages=submitted_count,
        )

        print("\n" + "=" * 60)
        print("CONCURRENCY TEST PASSED")
        print("=" * 60)

        print(f"Worker instances: {NUMBER_OF_WORKERS}")
        print(f"Threads per worker: {THREADS_PER_WORKER}")
        print(f"Potential concurrent tasks: "
              f"{NUMBER_OF_WORKERS * THREADS_PER_WORKER}")
        print(f"Events submitted: {submitted_count}")
        print("Events acknowledged: all")

    except (
        HTTPError,
        URLError,
        TimeoutError,
        FileNotFoundError,
        ValueError,
    ) as error:

        print("\nCONCURRENCY TEST FAILED")
        print(f"Reason: {error}")

        raise

    finally:
        # Always stop the worker processes created by this test.
        stop_workers(workers)


if __name__ == "__main__":
    main()
