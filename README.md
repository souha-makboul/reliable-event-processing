# Reliable Event Processing & Workflow Orchestration Platform

A distributed backend platform for ingesting, persisting, distributing, and reliably processing events through asynchronous workflows.

<p align="center">
  <strong>Python · FastAPI · PostgreSQL · SQLAlchemy · RabbitMQ · Docker · Jenkins</strong>
</p>

---

## Overview

Modern distributed applications rely on asynchronous communication to coordinate operations across multiple services. However, reliable event processing introduces challenges involving message delivery, concurrency, failure recovery, and duplicate execution.

This project implements a modular event-processing platform designed to address these challenges through a combination of REST APIs, persistent storage, message brokering, and independent background workers.

The platform provides an event ingestion API backed by PostgreSQL, asynchronous message distribution through RabbitMQ, and concurrent workers with configurable retry and dead-letter mechanisms.

It also incorporates database-backed idempotency to prevent successfully processed events from being executed again when duplicate messages are delivered.

The project demonstrates practical backend and platform engineering concepts, with an emphasis on reliability, fault tolerance, and maintainable architecture.

## Architecture

The platform separates event ingestion, persistence, asynchronous messaging, and background processing into independent components.

### System architecture

```mermaid
flowchart TB
    Client["External Applications"]

    subgraph API["Event Ingestion Layer"]
        FastAPI["FastAPI"]
        Validation["Pydantic Validation"]
        Service["Event Service"]
    end

    subgraph Storage["Persistence Layer"]
        DB[("PostgreSQL")]
        Events["Events Table"]
        Processed["Processed Events Table"]
    end

    subgraph Messaging["Messaging Layer"]
        Publisher["RabbitMQ Publisher"]
        Queue["Durable Event Queue"]
        Retry["Retry Queue"]
        DLQ["Dead-Letter Queue"]
    end

    subgraph Processing["Processing Layer"]
        Worker1["Worker Instance 1"]
        Worker2["Worker Instance 2"]
        ThreadPool["Concurrent Processing Threads"]
        Idempotency["Database-backed Idempotency"]
    end

    Client --> FastAPI
    FastAPI --> Validation
    Validation --> Service
    Service --> DB
    DB --> Events
    Service --> Publisher
    Publisher --> Queue

    Queue --> Worker1
    Queue --> Worker2
    Worker1 --> ThreadPool
    Worker2 --> ThreadPool
    ThreadPool --> Idempotency
    Idempotency --> Processed

    ThreadPool -->|"Processing failure"| Retry
    Retry -->|"After configured delay"| Queue
    Retry -->|"Retry limit exceeded"| DLQ
```

### Event processing lifecycle

1. An external application submits an event through the REST API.
2. FastAPI validates the request using Pydantic schemas.
3. The event is persisted in PostgreSQL.
4. The event publisher sends a persistent message to RabbitMQ.
5. RabbitMQ distributes messages to independent worker instances.
6. Workers process messages concurrently using thread pools.
7. PostgreSQL-backed idempotency checks prevent duplicate execution of successfully processed events.
8. Failed messages are republished to a retry queue.
9. Messages that exceed the configured retry limit are routed to a dead-letter queue.
10. RabbitMQ acknowledgements ensure messages are acknowledged only after successful handling or confirmed replacement publishing.

---

## Core Features

### 1. REST API for Event Ingestion

A FastAPI application exposes endpoints for creating and retrieving events.

Incoming requests are validated using Pydantic before reaching the service layer.

Example request:

```json
{
  "event_type": "order_created",
  "payload": {
    "order_id": 123,
    "customer": "Alice",
    "amount": 49.99,
    "currency": "EUR"
  }
}
```

Available endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health check |
| POST | `/events` | Create and publish an event |
| GET | `/events` | Retrieve events with pagination |

Interactive API documentation is available through Swagger UI.

### 2. Persistent Event Storage

PostgreSQL provides persistent storage for incoming events.

The event model includes:

- Unique event identifier.
- Event type.
- Flexible JSONB payload.
- Processing status.
- Creation timestamp.

SQLAlchemy manages database interactions, while Alembic handles schema migrations.

### 3. Asynchronous Messaging with RabbitMQ

RabbitMQ decouples event ingestion from background processing.

The publisher uses:

- Durable queues.
- Persistent messages.
- Publisher confirmations.
- Message identifiers.
- Explicit routing to the event queue.

This allows background processing to operate independently of the API request lifecycle.

### 4. Concurrent Event Processing

Independent worker instances consume messages from RabbitMQ.

Each worker uses a configurable thread pool to process multiple events concurrently.

The implementation includes:

- Configurable worker thread count.
- RabbitMQ prefetch limits.
- Manual message acknowledgements.
- Thread-safe acknowledgement scheduling.
- Support for multiple worker instances.

This architecture allows processing capacity to scale independently from the API.

### 5. Idempotent Event Processing

Database-backed idempotency prevents an event that has already completed processing from being executed again.

The implementation uses:

- A dedicated `processed_events` PostgreSQL table.
- Unique event identifiers.
- PostgreSQL transaction-level advisory locks.
- Duplicate detection before processing.
- Persistent records of successful processing.

Concurrent deliveries of the same event are serialized through database locking, preventing multiple workers from processing the same event simultaneously.

### 6. Retry and Dead-Letter Mechanisms

The platform includes configurable failure recovery mechanisms.

**Retry handling**

- Failed messages are republished to a dedicated retry queue.
- Retry attempts are tracked using message headers.
- A configurable message TTL determines the retry delay.
- Messages return to the main queue after the delay.

**Dead-letter handling**

- Messages exceeding the maximum retry count are routed to a dedicated dead-letter queue.
- Original messages are acknowledged only after replacement publishing is confirmed.
- Failed replacement publishing results in the original message being requeued.

These mechanisms improve resilience when processing errors occur.

### 7. Automated Testing and CI

The project includes automated tests using Pytest.

Testing covers:

- Event creation service.
- Database interaction through mocked sessions.
- Event retrieval and pagination.
- API endpoint behavior.
- Request validation.
- Error handling.

Jenkins provides a CI pipeline that checks out the project, prepares the Python environment, installs dependencies, configures the test database, and executes the test suites.

### 8. Containerized Infrastructure

Docker Compose orchestrates the local supporting infrastructure.

The development environment includes:

- PostgreSQL for persistent storage.
- RabbitMQ for asynchronous messaging.
- Jenkins for continuous integration.

This provides a reproducible environment for developing and running the platform.

---

## Technology Stack

| Technology | Role |
|---|---|
| Python | Main programming language |
| FastAPI | REST API and event ingestion |
| Pydantic | Request validation |
| PostgreSQL | Persistent event storage |
| SQLAlchemy | ORM and database interactions |
| Alembic | Database migrations |
| pg8000 | PostgreSQL driver |
| RabbitMQ | Asynchronous message broker |
| Pika | RabbitMQ Python client |
| Docker | Containerization |
| Docker Compose | Local infrastructure orchestration |
| Pytest | Automated testing |
| Jenkins | Continuous integration |
| Git | Version control |

---

## Project Structure

```text
reliable-event-processing/
│
├── src/
│   └── event_platform/
│       ├── api/
│       │   └── routes/
│       ├── core/
│       ├── db/
│       ├── models/
│       │   ├── event.py
│       │   └── processed_event.py
│       ├── schemas/
│       ├── services/
│       ├── messaging/
│       ├── workers/
│       │   └── event_worker.py
│       └── main.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── alembic/
│   └── versions/
│
├── docker-compose.yml
├── alembic.ini
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Running Locally

### Prerequisites

- Python 3.12 or later.
- Docker Desktop.
- Git.

### 1. Clone the repository

```bash
git clone <repository-url>
cd reliable-event-processing
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Configure the PostgreSQL and RabbitMQ connection URLs.

### 5. Start infrastructure

```powershell
docker compose up -d
```

### 6. Apply database migrations

From the project root:

```powershell
$env:PYTHONPATH = "src"
python -m alembic upgrade head
```

### 7. Start the API

```powershell
uvicorn event_platform.main:app --reload --app-dir src
```

### 8. Start an event worker

In another PowerShell terminal, activate the virtual environment and configure the Python path:

```powershell
$env:PYTHONPATH = "src"
python -m event_platform.workers.event_worker
```

### 9. Explore the API

Open:

[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

Use Swagger UI to create events and retrieve stored records.

---

## Engineering Concepts Demonstrated

- REST API design and validation.
- Layered backend architecture.
- Dependency injection.
- Relational database design.
- Database transactions and advisory locks.
- Object-relational mapping.
- Database schema migrations.
- Event-driven architecture.
- Asynchronous message distribution.
- Concurrent processing.
- Message acknowledgements and delivery guarantees.
- Idempotency and duplicate detection.
- Retry policies and dead-letter queues.
- Fault tolerance and recovery.
- Automated testing.
- Continuous integration.
- Containerized infrastructure.

## Future Work

The next stage of the project focuses on deployment and production-readiness improvements, including:

- Cloud deployment.
- Infrastructure as Code.
- Centralized metrics and monitoring.
- Distributed tracing.
- Expanded integration and failure-recovery testing.
- Transactional outbox implementation for stronger database-to-message-broker consistency.

---

## Author

Designed and developed as a hands-on backend and platform engineering project, exploring reliable event processing, asynchronous workflows, distributed systems, and fault-tolerant application architecture.
