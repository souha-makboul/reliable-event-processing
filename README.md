# Reliable Event Processing & Workflow Orchestration Platform

A backend platform for ingesting, persisting, distributing, and reliably processing events through asynchronous workflows.

<p align="center">
  <strong>Python · FastAPI · PostgreSQL · SQLAlchemy · RabbitMQ · Docker</strong>
</p>

---

## Overview

Modern distributed applications rely on events to communicate and trigger operations across multiple services.

However, processing events reliably introduces several engineering challenges:

- Handling incoming events and validating their structure.
- Persisting events without losing data.
- Decoupling event ingestion from downstream processing.
- Preventing duplicate event processing.
- Managing failures, retries, and message recovery.
- Ensuring reliable communication between services.
- Monitoring application health and processing performance.

This project aims to address these challenges by building a reliable, containerized event-processing platform using Python, FastAPI, PostgreSQL, and RabbitMQ.

The platform follows a modular architecture designed around asynchronous processing, fault tolerance, and observability.

## Architecture

The target architecture separates event ingestion, persistent storage, message publishing, and asynchronous processing.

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
        Outbox["Outbox Table"]
    end

    subgraph Messaging["Messaging Layer"]
        Publisher["Outbox Publisher"]
        Exchange["RabbitMQ Exchange"]
        Queue1["Processing Queue"]
        DLQ["Dead-Letter Queue"]
    end

    subgraph Processing["Processing Layer"]
        Worker1["Worker 1"]
        Worker2["Worker 2"]
        Idempotency["Idempotency Check"]
    end

    Results["Processing Results / Status"]

    Client --> FastAPI
    FastAPI --> Validation
    Validation --> Service

    Service -->|"Single database transaction"| DB
    DB --> Events
    DB --> Outbox

    Outbox --> Publisher
    Publisher --> Exchange
    Exchange --> Queue1

    Queue1 --> Worker1
    Queue1 --> Worker2

    Worker1 --> Idempotency
    Worker2 --> Idempotency

    Idempotency --> Results

    Queue1 -.->|"Retries exhausted"| DLQ
```

### Event processing lifecycle

1. An external application sends an event through the REST API.
2. FastAPI validates the incoming payload using Pydantic.
3. The event and an outgoing-message record are persisted in PostgreSQL.
4. An outbox publisher retrieves pending messages and publishes them to RabbitMQ.
5. RabbitMQ distributes messages to processing queues.
6. Independent workers consume and process events.
7. Idempotency mechanisms prevent unintended duplicate processing.
8. Failed messages are retried and eventually routed to a dead-letter queue when necessary.

The transactional outbox pattern is intended to ensure that event persistence and the recording of pending message publication happen within the same database transaction.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| FastAPI | REST API and event ingestion |
| Pydantic | Request validation and data schemas |
| PostgreSQL | Persistent event storage |
| SQLAlchemy | ORM and database interactions |
| pg8000 | PostgreSQL Python driver |
| RabbitMQ | Asynchronous message distribution |
| Docker | Containerization |
| Docker Compose | Local infrastructure orchestration |
| Pytest | Automated testing |
| Alembic | Database schema migrations |
| Prometheus | Planned metrics collection |
| Grafana | Planned monitoring dashboards |
| GitLab CI/CD or GitHub Actions | Planned automation pipelines |

## Core Features

### 1. Event Ingestion API

A REST API accepts events from external applications.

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

The API validates incoming data and returns an appropriate HTTP response.

### 2. Persistent Event Storage

Events are stored in PostgreSQL.

Each event contains:

- A unique identifier.
- An event type.
- A flexible JSONB payload.
- A creation timestamp.

### 3. Asynchronous Event Distribution

RabbitMQ will distribute events to independent consumers.

This separates event ingestion from downstream processing, allowing the API to acknowledge successfully persisted events without waiting for all processing tasks to finish.

### 4. Independent Event Workers

Dedicated workers will consume and process messages independently of the API.

This architecture will support multiple workers and different processing responsibilities.

### 5. Reliability and Fault Tolerance

Planned reliability mechanisms include:

- Transactional outbox pattern.
- Message acknowledgements.
- Automatic retries.
- Configurable retry limits.
- Dead-letter queues.
- Idempotent event processing.
- Failure handling and recovery.

### 6. Observability

The platform will progressively introduce:

- Structured application logs.
- Event processing status tracking.
- Metrics and performance monitoring.
- Error and failure visibility.
- Monitoring dashboards.

### 7. Containerized Infrastructure

Docker Compose provides a reproducible local environment for the application's infrastructure and supporting services.

---

## Project Structure

The intended project structure is:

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
│       ├── schemas/
│       ├── services/
│       ├── messaging/
│       ├── workers/
│       └── main.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── docs/
│
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

The structure will evolve as additional components are introduced.

---

## Running Locally

### Prerequisites

- Python
- Docker Desktop
- Git

### 1. Clone the repository

```bash
git clone <repository-url>
cd reliable-event-processing
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and configure the database connection.

### 5. Start the infrastructure

```powershell
docker compose up -d
```

### 6. Start the API

```powershell
uvicorn event_platform.main:app --reload --app-dir src
```

### 7. Explore the API

Open the interactive API documentation:

http://127.0.0.1:8000/docs

*Note: The local setup instructions and required services will evolve as additional components are implemented.*

---

## Engineering Concepts

This project explores practical backend and distributed-systems engineering concepts:

- REST API design.
- Layered application architecture.
- Object-Relational Mapping (ORM).
- Relational database design.
- Database transactions.
- Dependency injection.
- Containerization.
- Event-driven architecture.
- Asynchronous messaging.
- Message delivery guarantees.
- Idempotency and fault tolerance.
- Retry mechanisms and dead-letter queues.
- Transactional outbox pattern.
- Automated testing.
- CI/CD and observability.

## Project Status

**Currently under active development.**

The initial event ingestion API and PostgreSQL persistence layer have been implemented and tested.

RabbitMQ integration, asynchronous workers, and advanced reliability mechanisms are planned for subsequent development phases.

## Author

Developed as a hands-on backend and platform engineering project, focusing on reliable event processing, distributed systems, and cloud-native architecture.
