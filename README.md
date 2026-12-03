# Transorix

### Distributed Order and Transaction Processing Engine

Transorix is a backend engineering project focused on reliable,
consistent and scalable order processing, inventory management
and transaction orchestration.

The project is designed to explore real-world backend engineering
challenges, including database consistency, concurrent transactions,
idempotency, inventory reservations, distributed processing,
fault tolerance and system scalability.

Transorix is being developed incrementally across three versions,
starting with a transactional core and progressing toward a
distributed and scalable backend architecture.

> Current Version: V1.0 — Core Engine (In Development)

---

## Project Objectives

- Build a reliable backend order processing engine.
- Maintain inventory consistency under concurrent requests.
- Prevent inventory overselling and duplicate transactions.
- Implement atomic database transactions.
- Support idempotent business operations.
- Establish secure database access and configuration management.
- Introduce distributed processing and failure recovery.
- Evaluate system performance through load testing and monitoring.

---

## Technology Stack

### Currently Implemented

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| FastAPI | Backend API framework |
| Uvicorn | ASGI application server |
| PostgreSQL | Relational database |
| SQLAlchemy | ORM and database interaction |
| Psycopg | PostgreSQL database driver |
| Alembic | Database schema migrations |
| Pydantic Settings | Configuration management |
| Git | Version control |
| GitHub | Source code management |

### Planned Technologies

- Redis
- RabbitMQ
- Celery
- Docker and Docker Compose
- Nginx
- Prometheus
- Grafana
- k6
- GitHub Actions

---

## System Architecture

### Planned Application Request Flow

```text
Client / Swagger UI
         |
         v
      FastAPI
         |
         v
      API Routes
         |
         v
    Service Layer
         |
         v
   Repository Layer
         |
         v
  SQLAlchemy Session
         |
         v
  SQLAlchemy Engine
         |
         v
   Connection Pool
         |
         v
    Psycopg Driver
         |
         v
     PostgreSQL
```

The database connectivity infrastructure is implemented.
The business services, repositories and API routes are
being developed in subsequent stages.

### Database Access Architecture

```text
                     .env
                       |
                   config.py
                       |
          +------------+------------+
          |                         |
     AppSettings            MigrationSettings
          |                         |
      session.py            migrations/env.py
          |                         |
   SQLAlchemy Engine         SQLAlchemy Engine
          |                         |
      QueuePool                  NullPool
          |                         |
    transorix_app           transorix_migrator
          |                         |
          +------------+------------+
                       |
                  PostgreSQL
```

The application and migration environments use separate
database identities to maintain separation of responsibilities
and restricted database access.

---

## Database Architecture

### Product and Inventory Relationship

```text
products
+------------------+
| id (PK)          |<-----------------+
| sku (UNIQUE)     |                  |
| name             |                  |
| price            |                  |
| is_active        |              inventory
| created_at       |        +--------------------+
| updated_at       |        | product_id (PK,FK) |
+------------------+        | available_quantity |
                            | reserved_quantity  |
                            +--------------------+
```

The product table stores product information, while the
inventory table independently maintains stock quantities.

The current design permits at most one inventory record
per product.

### Products Table

| Column | Data Type | Constraint |
|---|---|---|
| id | INTEGER | Primary Key |
| sku | VARCHAR(50) | Unique, Not Null |
| name | VARCHAR(150) | Not Null |
| price | NUMERIC(12,2) | Greater than zero |
| is_active | BOOLEAN | Default true |
| created_at | TIMESTAMP WITH TIME ZONE | Default current timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | Default current timestamp |

### Inventory Table

| Column | Data Type | Constraint |
|---|---|---|
| product_id | INTEGER | Primary Key, Foreign Key |
| available_quantity | INTEGER | Non-negative, Default 0 |
| reserved_quantity | INTEGER | Non-negative, Default 0 |

### Database Integrity

The database currently enforces:

- Primary key constraints.
- Foreign key referential integrity.
- Unique product SKU values.
- Positive product prices.
- Non-negative available inventory quantities.
- Non-negative reserved inventory quantities.
- Required field constraints.

These constraints provide database-level protection against
invalid records independently of application-level validation.

---

## Database Security

Transorix maintains separate PostgreSQL roles.

| Role | Responsibility |
|---|---|
| postgres | Database administration |
| transorix_migrator | Schema creation and migration management |
| transorix_app | Restricted application database operations |

### Current Application Permissions

| Database Table | SELECT | INSERT | UPDATE | DELETE |
|---|---|---|---|---|
| products | Yes | No | No | No |
| inventory | Yes | No | Yes | No |

Additional permissions will be introduced only when required
by the corresponding business modules.

Database credentials are maintained through environment-based
configuration and excluded from version control.

---

## Current Project Structure

```text
transorix/
|
|-- app/
|   |
|   |-- core/
|   |   |-- __init__.py
|   |   +-- config.py
|   |
|   |-- db/
|   |   |-- __init__.py
|   |   |-- base.py
|   |   +-- session.py
|   |
|   |-- models/
|   |   |-- __init__.py
|   |   |-- product.py
|   |   +-- inventory.py
|   |
|   +-- main.py
|
|-- migrations/
|   |-- versions/
|   |   +-- 387680a083be_create_products_and_inventory_tables.py
|   |-- env.py
|   |-- script.py.mako
|   +-- README
|
|-- alembic.ini
|-- .env.example
|-- .gitignore
|-- requirements.txt
+-- README.md
```

The local `.env` file and Python virtual environment are
excluded from version control.

---

## Engineering Decisions

| Decision | Reason |
|---|---|
| Separate product and inventory tables | Separation of responsibilities and independent stock updates |
| Decimal-based pricing | Avoid floating-point precision errors |
| Database-level constraints | Enforce data integrity |
| Separate database roles | Restrict application privileges |
| SQLAlchemy ORM | Maintainable database modelling and operations |
| Connection pooling | Reuse database connections |
| Request-scoped session design | Avoid sharing sessions across concurrent requests |
| Alembic migrations | Controlled and reproducible schema evolution |
| Environment-based configuration | Avoid hardcoded credentials |
| Explicit transaction management | Support atomic business operations |

---

## Local Development Setup

### Prerequisites

- Python 3.13
- PostgreSQL
- Git
- A PostgreSQL database named `transorix_db`

### 1. Create a Virtual Environment

```powershell
py -m venv .venv
```

### 2. Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure PostgreSQL

Create the following PostgreSQL login roles using an
administrator account:

- `transorix_app`
- `transorix_migrator`

Both roles require access to `transorix_db`.

The migrator requires USAGE and CREATE permissions on the
public schema. The application requires USAGE permission.

Business table permissions are assigned through the
initial Alembic migration.

### 5. Configure Environment Variables

Create a local `.env` file using `.env.example` as a reference.

```ini
DATABASE_URL=postgresql+psycopg://transorix_app:your_password@localhost:5432/transorix_db

MIGRATION_DATABASE_URL=postgresql+psycopg://transorix_migrator:your_password@localhost:5432/transorix_db
```

Replace the placeholder credentials with actual local credentials.
URL-encode reserved characters in database passwords if required.

Never commit the `.env` file.

### 6. Apply Database Migrations

```powershell
alembic upgrade head
```

Verify the current migration:

```powershell
alembic current
```

### 7. Start the Backend Server

```powershell
python -m uvicorn app.main:app --reload
```

### Available URLs

| Interface | URL |
|---|---|
| Backend server | http://127.0.0.1:8000 |
| Health check | http://127.0.0.1:8000/health |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |

---

## Database Migration Management

Alembic is used to manage database schema revisions.

```text
SQLAlchemy Models
        |
        v
   Base.metadata
        |
        v
 Alembic Autogeneration
        |
        v
 Migration Script
        |
        v
 Developer Review
        |
        v
 PostgreSQL Schema
```

### Common Migration Commands

```powershell
alembic current
alembic history
alembic revision --autogenerate -m "migration description"
alembic upgrade head
```

Automatically generated migrations are reviewed before execution.

### Migration History

| Revision | Description | Status |
|---|---|---|
| 387680a083be | Create products and inventory tables | Applied |

---

## Implementation Verification

The following operations have been successfully verified:

- PostgreSQL application-role connectivity.
- Alembic database connectivity.
- SQLAlchemy model registration.
- Migration script generation.
- Successful migration execution.
- Product and Inventory table creation.
- Application-role read access to both business tables.

### Application Connectivity Result

```text
('transorix_db', 'transorix_app')
```

### Current Migration Revision

```text
387680a083be (head)
```

### Initial Table Record Count

```text
products:  0
inventory: 0
```

Both business tables have been created successfully and
are ready for initial data seeding.

Automated business logic, concurrency and performance tests
will be introduced as the corresponding modules are implemented.

---

## Development Roadmap

### V1.0 — Core Transaction Processing Engine

Focus: Database correctness and reliable business operations.

#### Chunk 1.1 — Project Setup

- [x] Initialize Git repository.
- [x] Configure Python virtual environment.
- [x] Install FastAPI and Uvicorn.
- [x] Implement initial health-check endpoint.
- [x] Configure GitHub integration.

#### Chunk 1.2 — Database Foundation

- [x] Configure PostgreSQL database.
- [x] Create application and migration roles.
- [x] Configure schema permissions.
- [x] Implement environment-based configuration.
- [x] Implement SQLAlchemy engine.
- [x] Configure connection pooling.
- [x] Implement session lifecycle management.
- [x] Implement declarative base.
- [x] Configure Alembic.
- [x] Verify database connectivity.

#### Chunk 1.3 — Database Design and Modelling

- [x] Implement Product model.
- [x] Implement Inventory model.
- [x] Establish primary and foreign keys.
- [x] Implement database constraints.
- [x] Register models with Alembic.
- [x] Generate initial migration.
- [x] Review and execute initial migration.
- [x] Configure application table permissions.
- [x] Verify table creation and read access.
- [ ] Seed initial product and inventory records.
- [ ] Implement Order model.
- [ ] Implement Order Item model.
- [ ] Implement Payment model.
- [ ] Implement Idempotency model.

#### Chunk 1.4 — Core Business Modules

- [ ] Product repository and APIs.
- [ ] Inventory repository and APIs.
- [ ] Order creation and management.
- [ ] Inventory reservation lifecycle.
- [ ] Simulated payment processing.
- [ ] Order state management.
- [ ] Business validation and error handling.

#### Chunk 1.5 — Transaction and Concurrency Engineering

- [ ] Atomic database transactions.
- [ ] Concurrency-safe inventory updates.
- [ ] Inventory overselling prevention.
- [ ] Database row locking.
- [ ] Deadlock prevention and handling.
- [ ] Idempotency implementation.
- [ ] Duplicate request prevention.
- [ ] Transaction rollback and failure handling.

#### Chunk 1.6 — Testing and System Validation

- [ ] Unit testing.
- [ ] Database integration testing.
- [ ] API testing.
- [ ] Concurrent request testing.
- [ ] Transaction correctness validation.
- [ ] Failure scenario testing.
- [ ] Initial performance benchmarking.

---

### V2.0 — Distributed Transaction Processing

Focus: Distributed execution and failure resilience.

Planned features:

- [ ] Message broker integration.
- [ ] Asynchronous background workers.
- [ ] Event-driven order processing.
- [ ] Transactional outbox pattern.
- [ ] Retry mechanisms and backoff.
- [ ] Idempotent message processing.
- [ ] Distributed transaction compensation.
- [ ] Failure recovery and reconciliation.
- [ ] Multi-instance backend execution.

---

### V3.0 — Scalability and Production Engineering

Focus: Performance, scalability and operational reliability.

Planned features:

- [ ] Redis caching.
- [ ] Rate limiting.
- [ ] Horizontal scaling.
- [ ] Load balancing.
- [ ] Database indexing and query optimization.
- [ ] Load and stress testing.
- [ ] Application metrics and monitoring.
- [ ] Containerization.
- [ ] CI/CD pipeline.
- [ ] Deployment and performance documentation.

---

## Project Status

| Version | Status |
|---|---|
| V1.0 — Core Engine | In Development |
| V2.0 — Distributed Engine | Planned |
| V3.0 — Scalability and Production Engineering | Planned |

**Current milestone:** Product and Inventory database models
implemented, migrated and verified in PostgreSQL.

**Next milestone:** Initial data seeding and database-backed
product APIs.

**Last updated:** December 3, 2026

---

## Project Scope

Transorix is a backend-focused engineering project.

API interaction and manual verification are performed using
Swagger UI rather than a dedicated frontend application.

Payment processing will be simulated. The project does not
process real financial transactions.

The project emphasizes system correctness, maintainability,
concurrency, distributed processing and measurable performance.

---

## Development Philosophy

- Prioritize correctness before scalability.
- Enforce data integrity at the database level.
- Maintain explicit transaction boundaries.
- Follow the principle of least privilege.
- Implement and validate features incrementally.
- Measure performance before introducing optimizations.
- Maintain meaningful Git commits and technical documentation.