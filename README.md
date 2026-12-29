# Transorix
### Order and Transaction Orchestration Platform

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00)](https://www.sqlalchemy.org/)
[![REST API](https://img.shields.io/badge/API-REST-blue)](#api-reference)

## Overview

Transorix is a backend order and transaction orchestration platform designed to manage product catalogs, inventory reservations, order processing, and payment lifecycle operations while maintaining transactional consistency under concurrent requests and execution failures.

The platform focuses on the engineering challenges associated with transaction-intensive systems, including duplicate request prevention, inventory consistency, concurrent resource access, transaction atomicity, and controlled recovery from failures.

Transorix Core, Version 1.0, establishes the foundational transaction engine using a layered backend architecture and PostgreSQL-backed persistence. This foundation is designed to support subsequent distributed-system and scalability enhancements without requiring a complete redesign of the core business logic.

---

## Engineering Objectives

- Maintain accurate inventory under competing and simultaneous requests.
- Prevent overselling through atomic database operations.
- Ensure consistent order and payment lifecycle transitions.
- Prevent duplicate transactions through persistent idempotency management.
- Maintain transactional integrity during unexpected execution failures.
- Enforce authentication, role-based authorization, and least-privilege database access.
- Establish an isolated, reproducible automated testing environment.
- Provide a maintainable foundation for distributed execution and future performance optimization.

---

## Technology Stack

| Technology | Responsibility |
|---|---|
| Python 3.13 | Application development |
| FastAPI | REST API framework |
| Uvicorn | ASGI application server |
| PostgreSQL | Relational persistence and transaction management |
| SQLAlchemy | ORM and database operations |
| Psycopg | PostgreSQL database connectivity |
| Alembic | Database schema migration management |
| Pydantic | Request and response validation |
| Argon2id | Secure password hashing |
| JWT | Token-based authentication |
| Pytest | Automated regression and integration testing |
| HTTPX | Programmatic HTTP testing |
| Pytest-Cov | Application code coverage analysis |
| Git | Source control and release management |

---

## System Architecture

Transorix Core follows a layered architecture that separates API communication, business rules, persistence, configuration, and security responsibilities.

```mermaid
flowchart TD
    A[API Client] --> B[FastAPI Application]
    B --> C[API Routes]
    C --> D[Request Validation]
    C --> E[Authentication and Authorization]
    D --> F[Service Layer]
    E --> F
    F --> G[Idempotency Management]
    F --> H[Domain Business Logic]
    G --> I[Repository Layer]
    H --> I
    I --> J[SQLAlchemy Sessions and ORM Models]
    J --> K[(PostgreSQL)]
    L[Application Configuration] --> E
    L --> J
    M[Alembic Migrations] --> K
```

### Architectural Responsibilities

| Layer | Responsibility |
|---|---|
| Core | Environment configuration, password security, and JWT operations |
| Routes | HTTP endpoint definitions, request handling, and response translation |
| Dependencies | Authentication and role-based authorization |
| Schemas | Request validation and response contracts |
| Services | Business rules, transaction orchestration, and domain-level exceptions |
| Repositories | Database queries, persistence, locking, and atomic data operations |
| Models | Relational entity definitions and database constraints |
| Database | Connection management, SQLAlchemy sessions, and transaction execution |
| Migrations | Version-controlled schema evolution |
| Tests | Automated functional, concurrency, and recovery verification |

---

## Project Structure

```text
transorix/
├── app/
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   │
│   ├── db/
│   │   ├── base.py
│   │   └── session.py
│   │
│   ├── dependencies/
│   │   └── auth.py
│   │
│   ├── models/
│   │   ├── user.py
│   │   ├── product.py
│   │   ├── inventory.py
│   │   ├── inventory_movement.py
│   │   ├── order.py
│   │   ├── order_item.py
│   │   ├── payment.py
│   │   └── idempotency_key.py
│   │
│   ├── schemas/
│   │   ├── user.py
│   │   ├── product.py
│   │   ├── inventory.py
│   │   ├── order.py
│   │   └── payment.py
│   │
│   ├── repositories/
│   │   ├── user.py
│   │   ├── product.py
│   │   ├── inventory.py
│   │   ├── inventory_movement.py
│   │   ├── order.py
│   │   ├── payment.py
│   │   └── idempotency.py
│   │
│   ├── services/
│   │   ├── auth.py
│   │   ├── product.py
│   │   ├── inventory.py
│   │   ├── order.py
│   │   ├── payment.py
│   │   └── idempotency.py
│   │
│   ├── routes/
│   │   ├── auth.py
│   │   ├── products.py
│   │   ├── inventory.py
│   │   ├── orders.py
│   │   └── payments.py
│   │
│   └── main.py
│
├── migrations/
│   ├── versions/
│   └── env.py
│
├── scripts/
│
├── tests/
│   ├── conftest.py
│   ├── integration/
│   │   ├── test_database.py
│   │   ├── test_fixtures.py
│   │   ├── test_auth.py
│   │   ├── test_products.py
│   │   ├── test_transactions.py
│   │   ├── test_idempotency.py
│   │   └── test_fault_injection.py
│   │
│   └── concurrency/
│       └── test_concurrency.py
│
├── alembic.ini
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
└── README.md
```

---

## Core Functional Capabilities

### Authentication and Authorization

The authentication subsystem provides secure customer registration, credential verification, JWT-based authentication, and role-based access control.

Passwords are stored using Argon2id hashing. Protected operations validate token authenticity, expiration, account status, and the permissions associated with the authenticated user.

Public registration is restricted to customer accounts. Administrative privileges cannot be assigned through customer registration requests.

### Product Catalog Management

The catalog subsystem supports product creation, retrieval, modification, and deactivation.

Administrative operations are separated from public catalog access. Product identifiers and SKU uniqueness are maintained through relational database constraints, while monetary values use decimal-based representations to avoid floating-point precision errors.

Product creation also establishes the associated inventory record.

### Inventory Management

Inventory is represented through separate available and reserved quantities.

Order creation transfers the requested quantity from available inventory into reserved inventory. Successful payments consume the reservation, while failed payments release it back into available inventory.

Administrative restocking uses atomic inventory increments and records the corresponding inventory movement for auditability.

### Order Orchestration

Order processing coordinates product validation, price calculation, inventory reservation, order creation, and order-item persistence within a database transaction.

Multi-product orders are processed using deterministic product ordering to reduce the risk of inconsistent lock acquisition and database deadlocks.

Order items retain their purchase-time unit prices, preserving historical transaction values independently of later catalog modifications.

### Payment Processing

The payment subsystem implements a simulated payment lifecycle to validate transaction orchestration without requiring an external payment provider.

Successful payment outcomes confirm orders and consume reserved inventory. Failed outcomes cancel orders and release inventory reservations.

Order-level locking and payment uniqueness constraints protect against repeated or competing payment operations.

---

## Order Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PendingPayment: Order and inventory reservation

    PendingPayment --> Confirmed: Payment succeeded
    PendingPayment --> Cancelled: Payment failed

    Confirmed --> [*]
    Cancelled --> [*]
```

| Order State | Inventory Behavior |
|---|---|
| Pending payment | Requested inventory remains reserved |
| Confirmed | Reserved inventory is consumed |
| Cancelled | Reserved inventory returns to available stock |

---

## Idempotency Management

Transorix implements persistent idempotency for order creation, payment processing, and inventory restocking.

Each protected operation accepts a client-provided `Idempotency-Key` header. The server calculates a deterministic SHA-256 fingerprint of the relevant request data and associates it with the authenticated user, operation, and supplied key.

Idempotency records are scoped using a composite unique constraint across:

- User identifier
- Operation
- Idempotency key

```mermaid
flowchart TD
    A[Incoming Transaction Request] --> B[Authenticate Request]
    B --> C[Generate Request Fingerprint]
    C --> D[Claim Idempotency Key]
    D --> E{Key Already Exists?}

    E -->|No| F[Execute Business Operation]
    F --> G[Persist Response]
    G --> H[Commit Transaction]
    H --> I[Return Response]

    E -->|Yes| J{Fingerprint Matches?}
    J -->|No| K[409 Conflict]
    J -->|Yes| L{Operation Completed?}
    L -->|Yes| M[Replay Stored Response]
    L -->|No| N[Operation In Progress Conflict]

    F -->|Execution Failure| O[Rollback Transaction]
```

| Request Condition | Behavior |
|---|---|
| New key | Execute the operation |
| Existing key with matching request | Replay the persisted response |
| Existing key with different request | Reject with a conflict response |
| Same key used by different users | Process independently |
| Same key used for different operations | Process independently |
| Transaction failure before commit | Roll back the operation and its idempotency claim |

Business operations and their idempotency records share the same transaction boundary, preventing committed business changes from becoming detached from their corresponding idempotency results.

---

## Concurrency and Transaction Management

Transorix uses PostgreSQL transaction guarantees, atomic updates, row-level locking, and database constraints to maintain consistency when competing requests access shared resources.

### Concurrency Protection

| Engineering Challenge | Protection Mechanism |
|---|---|
| Inventory overselling | Conditional atomic updates |
| Lost inventory updates | Database-side atomic increments |
| Duplicate orders | Persistent idempotency constraints |
| Concurrent payments | Order-level row locking and payment uniqueness |
| Multi-product contention | Deterministic product processing order |
| Partial transaction persistence | Shared transaction boundaries and rollback |
| Conflicting idempotency requests | Request fingerprint comparison |

### Concurrent Inventory Reservation

```mermaid
flowchart TD
    A[Available Inventory: 100] --> B[Customer A Requests 80]
    A --> C[Customer B Requests 80]
    B --> D[Atomic Inventory Reservation]
    C --> D
    D --> E[One Transaction Succeeds]
    D --> F[Competing Transaction Rejected]
    E --> G[Available: 20 / Reserved: 80]
```

Concurrency correctness is verified using independent API clients, separate database sessions, concurrent Python threads, and synchronization at selected SQL execution points.

---

## Database Architecture

```mermaid
erDiagram
    USERS ||--o{ ORDERS : places
    USERS ||--o{ INVENTORY_MOVEMENTS : performs
    USERS ||--o{ IDEMPOTENCY_KEYS : owns
    PRODUCTS ||--|| INVENTORY : maintains
    PRODUCTS ||--o{ ORDER_ITEMS : references
    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : records
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--o| PAYMENTS : receives
```

| Entity | Responsibility |
|---|---|
| `users` | User identity, credentials, roles, and account status |
| `products` | Product catalog and pricing |
| `inventory` | Available and reserved stock |
| `inventory_movements` | Administrative inventory audit records |
| `orders` | Order lifecycle and transaction totals |
| `order_items` | Individual products, quantities, and purchase-time prices |
| `payments` | Payment outcomes and unique transaction references |
| `idempotency_keys` | Request fingerprints, operation state, and persisted responses |

Database schema evolution is managed using Alembic migrations. Relational integrity is enforced through primary keys, foreign keys, unique constraints, check constraints, and indexed access paths.

---

## Security Architecture

The platform applies security controls across application and persistence boundaries.

- Argon2id password hashing with automatically generated salts.
- Signed JWT access tokens with expiration validation.
- Active-account verification for authenticated requests.
- Role-based customer and administrator authorization.
- Strict request-schema validation.
- Sanitized validation errors to prevent password exposure.
- Environment-based credential and secret management.
- Separate application and database migration roles.
- Restricted database permissions aligned with the principle of least privilege.

Application authorization determines which business operations a user may perform. PostgreSQL permissions independently restrict the database operations available to the application runtime.

---

## API Reference

### Authentication

| Method | Endpoint | Authorization |
|---|---|---|
| POST | `/auth/register` | Public |
| POST | `/auth/login` | Public |
| GET | `/auth/me` | Authenticated user |

### Product Catalog

| Method | Endpoint | Authorization |
|---|---|---|
| GET | `/products` | Public |
| GET | `/products/{product_id}` | Public |
| POST | `/products` | Administrator |
| PATCH | `/products/{product_id}` | Administrator |

### Inventory

| Method | Endpoint | Authorization |
|---|---|---|
| GET | `/inventory` | Administrator |
| GET | `/inventory/{product_id}` | Administrator |
| POST | `/inventory/{product_id}/restock` | Administrator |

### Transactions

| Method | Endpoint | Authorization |
|---|---|---|
| POST | `/orders` | Customer |
| POST | `/orders/{order_id}/payment` | Customer |

Interactive API documentation is provided through Swagger UI at `/docs`.

---

## Automated Testing and Quality Assurance

Transorix includes automated API integration, regression, concurrency, and fault-injection tests backed by an isolated PostgreSQL database.

The test suite executes the actual FastAPI application through programmatic HTTP requests and independently verifies persisted database state.

An isolated test database, independent credentials, reusable test fixtures, and controlled database cleanup prevent test operations from modifying development records.

### Testing Architecture

```mermaid
flowchart TD
    A[Pytest] --> B[Reusable Fixtures]
    B --> C[FastAPI TestClient]
    B --> D[Test Data Preparation]
    C --> E[Actual Application Routes]
    E --> F[Services and Repositories]
    F --> G[Test Database Session]
    D --> H[(Isolated PostgreSQL Test Database)]
    G --> H
    H --> I[Database and Response Assertions]
    I --> J[Test Data Cleanup]

    K[(Development Database)]
```

### V1 Verification Results

| Testing Category | Passed Tests |
|---|---:|
| Testing infrastructure and fixtures | 4 |
| Authentication and authorization | 12 |
| Order and payment transactions | 4 |
| Idempotency and duplicate prevention | 6 |
| Concurrency and race conditions | 6 |
| Fault injection and recovery | 6 |
| Product catalog management | 12 |
| **Total** | **50** |

| Quality Metric | Measured Result |
|---|---:|
| Automated test success rate | 100% |
| Application statement coverage | 95% |
| Executable application statements | 769 |
| Covered statements | 731 |
| Failed tests | 0 |
| Test execution duration | 36.76 seconds |

Results were recorded during the V1 verification run on 24 December 2026. Execution duration is specific to the local test environment and is not a production-performance benchmark.

### Fault-Injection Verification

Controlled exceptions are introduced at selected database execution boundaries to verify transaction rollback.

The test suite verifies that failed order, payment, and restocking operations do not leave partial business records, inconsistent inventory, or persistent incomplete idempotency claims.

Recovery is verified by retrying the original operation using the same idempotency key after the injected failure has been removed.

---

## Local Development

### Prerequisites

- Python 3.13
- PostgreSQL
- Git
- PostgreSQL application and migration roles
- A provisioned development database

### Installation

```bash
git clone <repository-url>
cd transorix
python -m venv .venv
```

Activate the virtual environment and install the application dependencies:

```bash
python -m pip install -r requirements.txt
```

### Environment Configuration

Application and migration credentials are configured independently through environment variables.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Restricted application database connection |
| `MIGRATION_DATABASE_URL` | Database migration connection |
| `JWT_SECRET_KEY` | Access-token signing secret |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token expiration period |

Development credentials are stored locally in `.env` and excluded from version control.

Database roles and schema permissions must be provisioned before applying migrations.

### Database Migration

```bash
alembic upgrade head
```

### Application Startup

```bash
python -m uvicorn app.main:app
```

Local API documentation:

http://127.0.0.1:8000/docs

---

## Running Automated Tests

Testing requires a separately provisioned PostgreSQL database with dedicated test application and migration roles.

Test database credentials are configured in `.env.test` using:

- `TEST_DATABASE_URL`
- `TEST_MIGRATION_DATABASE_URL`

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Apply the existing schema migrations to the test database:

```bash
alembic -x environment=test upgrade head
```

The test application role must be granted the required runtime table, column, and sequence privileges separately from the migration role.

### Test Environment Provisioning

The isolated testing environment can be reproduced using the database provisioning scripts maintained within the repository.

The development database and its restricted application and migration roles must be configured first.

Provision the dedicated test roles and database using PostgreSQL's command-line client:

```bash
psql -U postgres -d postgres -f scripts/provision_test_database.sql
```

Create a local `.env.test` configuration using `.env.test.example` as the template and supply the corresponding database credentials.

Apply the existing database migrations:

```bash
alembic -x environment=test upgrade head
```

Establish restricted runtime permissions:

```bash
psql -U postgres -d transorix_test_db -f scripts/grant_test_permissions.sql
```

Install development dependencies and execute the automated test suite:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

The database provisioning script is intended for first-time installation. Existing test environments do not require database or role recreation.

### Execute the Complete Test Suite

```bash
python -m pytest -v
```

### Execute Concurrency Tests

```bash
python -m pytest -m concurrency -v
```

### Measure Application Coverage

```bash
python -m pytest --cov=app --cov-report=term-missing
```

Test fixtures automatically prepare and remove test data. The test database must contain disposable records only.

---

## Version Roadmap

| Version | Engineering Focus |
|---|---|
| **V1.0 — Transorix Core** | Transactional correctness, authentication, persistence, idempotency, concurrency protection, and automated verification |
| V2.0 — Transorix Distributed | Distributed execution, asynchronous processing, message-driven communication, and service coordination |
| V3.0 — Transorix Scale | Caching, performance optimization, load testing, rate limiting, and scalability engineering |

### V1 Scope

Transorix Core establishes a single-instance backend application with PostgreSQL-backed transaction orchestration.

External payment gateway integration, multi-instance distributed execution, message-broker processing, automated reservation expiration, and production-scale performance validation are outside the V1 scope.

These capabilities represent subsequent engineering milestones rather than implemented V1 features.

---

## Project Status

**Transorix Core — V1.0**

The foundational transaction engine has been implemented and verified through 50 passing automated tests with 95% measured application statement coverage.

The architecture establishes a transactionally consistent foundation for subsequent distributed-system and scalability enhancements.

---

## V2 — Distributed Transaction Engine

Version 2 extends Transorix from a transactionally consistent backend into an event-driven distributed processing platform.

The existing transactional foundation remains intact while independently operating messaging and processing components are introduced to improve reliability, decouple business operations, and support asynchronous event processing.

Apache Kafka has been selected as the event streaming infrastructure for communication between application components.

### Messaging Infrastructure

| Component | Technology | Responsibility |
|---|---|---|
| Container runtime | Docker | Isolated infrastructure execution |
| Infrastructure orchestration | Docker Compose | Reproducible service configuration |
| Event streaming | Apache Kafka 4.4.0 | Durable event storage and distribution |
| Cluster coordination | KRaft | Kafka cluster metadata management |
| Python Kafka client | confluent-kafka 2.16.2 | Producer, consumer and administrative communication |
| Persistent storage | Docker Volumes | Kafka data persistence |
| Transactional persistence | PostgreSQL | Business state and transaction integrity |

### Infrastructure Architecture

```text
Windows Host
│
├── Transorix Backend
│   ├── FastAPI
│   ├── SQLAlchemy
│   └── Python Kafka Client
│
├── PostgreSQL
│   └── Transactional persistence
│
└── Docker Desktop
    └── WSL 2
        └── Apache Kafka
            ├── Broker
            ├── KRaft Controller
            ├── Business Topics
            └── Persistent Data Volume
```

Kafka operates as an independently running infrastructure component. The existing FastAPI application and PostgreSQL database remain outside the Kafka container.

### Kafka Infrastructure Configuration

The local messaging environment is defined through Docker Compose, providing a consistent and reproducible infrastructure configuration.

| Configuration | Value |
|---|---|
| Kafka version | 4.4.0 |
| Cluster coordination | KRaft |
| Broker count | 1 |
| Controller count | 1 |
| Host listener | localhost:9092 |
| Internal listener | kafka:19092 |
| Controller listener | 29093 |
| Partitions per business topic | 3 |
| Replication factor | 1 |
| Persistent volume | kafka_data |
| Automatic topic creation | Disabled |

The single-node configuration is intended for local development and distributed application verification. Production-level broker redundancy and high availability are outside the current infrastructure scope.

### Business Messaging Topology

| Topic | Responsibility | Intended Partition Key |
|---|---|---|
| `transorix.orders.v1` | Order and payment lifecycle events | Order ID |
| `transorix.inventory.v1` | Inventory state and movement events | Product ID |
| `transorix.order-commands.v1` | Order lifecycle processing commands | Order ID |

Versioned topic names establish a foundation for controlled messaging contract evolution.

Partitioning supports concurrent event processing while preserving ordering within individual partitions.

### Infrastructure Provisioning

Kafka infrastructure provisioning is separated from application business logic.

```text
transorix/
├── compose.yaml
├── requirements.txt
└── scripts/
    ├── seed_data.py
    ├── provision_test_database.sql
    ├── grant_test_permissions.sql
    └── provision_kafka_topics.py
```

- `compose.yaml` defines Kafka container configuration, network listeners, resource settings and persistent storage.
- `provision_kafka_topics.py` provisions the required business topics through the Kafka Admin API.
- Topic provisioning supports repeated execution without duplicating existing topics.
- The Python Kafka client provides the communication foundation for subsequent producer and consumer implementations.

### Infrastructure Initialization

```bash
docker compose up -d
python -m scripts.provision_kafka_topics
```

### Infrastructure Verification

The messaging infrastructure has been verified through:

- Kafka broker startup and network connectivity.
- Kafka protocol-level communication.
- Topic creation and partition inspection.
- Console producer and consumer communication.
- Real-time event delivery.
- Python-based broker metadata retrieval.
- Repeatable business topic provisioning.

### Target Distributed Transaction Architecture

```text
                 Client Request
                        │
                        ▼
                    FastAPI
                        │
                        ▼
                Business Services
                        │
                        ▼
                  PostgreSQL
              ┌─────────┴─────────┐
              │                   │
       Business Records      Outbox Events
                                  │
                                  ▼
                           Outbox Publisher
                                  │
                                  ▼
                            Apache Kafka
                                  │
                     ┌────────────┴────────────┐
                     │                         │
                     ▼                         ▼
              Event Consumers          Lifecycle Consumers
                     │                         │
                     └────────────┬────────────┘
                                  │
                                  ▼
                             PostgreSQL
```

The target architecture introduces durable event publication, independently executing consumers, transaction recovery mechanisms and asynchronous lifecycle processing.

Business transaction persistence and event publication will be coordinated through the transactional outbox pattern.

Consumer-side idempotency will protect database operations against duplicate event delivery.

### V2 Implementation Status

| Capability | Status |
|---|---|
| Docker infrastructure | Completed |
| Kafka broker configuration | Completed |
| Persistent Kafka storage | Completed |
| Producer and consumer smoke testing | Completed |
| Python Kafka connectivity | Completed |
| Business topic provisioning | Completed |
| Versioned event contracts | Pending |
| Application producer integration | Pending |
| Transactional outbox | Pending |
| Idempotent event consumers | Pending |
| Retry and dead-letter processing | Pending |
| Reservation expiry and compensation | Pending |
| Distributed failure recovery | Pending |
| Distributed integration testing | Pending |

---

## Release Roadmap

| Version | Engineering Focus | Status |
|---|---|---|
| V1 — Transorix Core | Transaction integrity, authentication, authorization, concurrency control and idempotency | Released — v1.0.0 |
| V2 — Transorix Distributed | Event-driven architecture, Kafka integration and distributed reliability | In Development |
| V3 — Transorix Scale | Performance optimization, caching, scalability, observability and deployment automation | Planned |