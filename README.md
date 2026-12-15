# Transorix

### Distributed Order and Transaction Processing Engine

## Overview

I am building Transorix as a backend-only order and transaction processing engine focused on data consistency, transaction reliability, concurrency correctness, and distributed system design.

The objective is to build a system capable of processing orders, managing inventory, handling simulated payments, and preventing inconsistent or duplicate operations under concurrent requests.

Rather than building a conventional e-commerce application, I am focusing on the backend engineering challenges behind reliable transaction processing.

The project is being developed incrementally across three versions.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| FastAPI | REST API development |
| Uvicorn | ASGI server |
| PostgreSQL | Relational database |
| SQLAlchemy | ORM and database session management |
| Psycopg | PostgreSQL database driver |
| Alembic | Database schema migration management |
| Pydantic | Request and response validation |
| Pydantic Settings | Environment-based configuration |
| Argon2id | Password hashing and verification |
| Git and GitHub | Version control |

## System Architecture

The application follows a layered architecture that separates HTTP communication, business logic, database access, and persistence.

    Client / Swagger UI
            |
         Uvicorn
            |
         FastAPI
            |
          Routes
            |
          Services
            |
       Repositories
            |
        SQLAlchemy
            |
        PostgreSQL

Supporting components:

- Schemas: Request validation and response serialization.
- Models: Database table definitions and integrity constraints.
- Security: Password hashing and verification.
- Configuration: Environment variables and application settings.
- Migrations: Database schema version management.

Simple read operations communicate directly with repositories, while operations involving business logic and transaction management use the service layer.

## Current Implementation

### Backend Foundation

- FastAPI application with modular route registration.
- Environment-based configuration.
- SQLAlchemy engine and request-scoped database sessions.
- PostgreSQL integration using Psycopg.
- Alembic migration infrastructure.

### Database Security

I use separate PostgreSQL roles to distinguish runtime database operations from schema migration operations.

- `transorix_app`: Restricted runtime database role.
- `transorix_migrator`: Database schema migration role.

Permissions are assigned according to the principle of least privilege. Application credentials are stored outside the source code using environment variables.

### Product Catalog and Inventory

- Product and inventory database models.
- Unique product identifiers and SKU constraints.
- Positive product price validation.
- Non-negative inventory quantity constraints.
- Development seed data containing 10 products and their inventory records.
- Product and inventory retrieval APIs.
- Filtering of inactive products from the public catalog.

### User Registration

The registration module introduces a dedicated service layer for business logic and transaction management.

Implemented functionality includes:

- User model with unique email addresses.
- Email validation and normalization.
- Argon2id password hashing and verification.
- Customer and administrator role definitions.
- Default customer role assignment at the database level.
- Restricted registration fields.
- Duplicate email detection and database constraint handling.
- Transaction commit and rollback.
- Response schemas that exclude password hashes.

The registration flow is separated into route, service, repository, security, schema, and database model components.

Login, JWT authentication, and role-based access control are currently pending.

## Transaction Management

I keep database transaction ownership within the service layer rather than committing independently inside repository functions.

Repository functions perform database operations using the SQLAlchemy session. The service layer determines whether the overall operation should commit or roll back.

User registration is the first implementation of this approach. The same transaction management principles will be extended to order creation, inventory reservations, and simulated payment processing.

## Available API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health status |
| GET | `/products` | Retrieve active products |
| GET | `/products/{product_id}` | Retrieve an individual product |
| GET | `/inventory` | Retrieve inventory records |
| GET | `/inventory/{product_id}` | Retrieve product inventory |
| POST | `/auth/register` | Register a customer account |

Inventory endpoints are currently intended for local development and will be protected through role-based access control.

## Project Structure

    transorix/
    ├── app/
    │   ├── core/
    │   │   ├── config.py
    │   │   └── security.py
    │   ├── db/
    │   │   ├── base.py
    │   │   └── session.py
    │   ├── models/
    │   │   ├── product.py
    │   │   ├── inventory.py
    │   │   └── user.py
    │   ├── schemas/
    │   │   ├── product.py
    │   │   ├── inventory.py
    │   │   └── user.py
    │   ├── repositories/
    │   │   ├── product.py
    │   │   ├── inventory.py
    │   │   └── user.py
    │   ├── services/
    │   │   └── auth.py
    │   ├── routes/
    │   │   ├── products.py
    │   │   ├── inventory.py
    │   │   └── auth.py
    │   └── main.py
    ├── migrations/
    │   └── versions/
    ├── scripts/
    │   └── seed_data.py
    ├── alembic.ini
    ├── requirements.txt
    ├── .gitignore
    └── README.md

## Local Development

Create a Python virtual environment and install the project dependencies.

    python -m venv .venv
    pip install -r requirements.txt

Activate the virtual environment before installing dependencies.

Configure PostgreSQL with the required database, restricted roles, and permissions.

Create a local `.env` file containing the following environment variables:

    DATABASE_URL
    MIGRATION_DATABASE_URL

The runtime and migration database URLs use separate PostgreSQL roles. Actual credentials must not be committed to version control.

Apply the existing database migrations:

    alembic upgrade head

Populate the development catalog:

    python -m scripts.seed_data

Start the application:

    python -m uvicorn app.main:app --reload

Access the interactive API documentation at:

http://127.0.0.1:8000/docs

## Development Roadmap

### V1 — Core Transaction Processing Engine

**Status: In Progress**

- [x] Project setup and version control
- [x] Database foundation and migrations
- [x] Product and inventory models
- [x] Development seed data
- [x] Product retrieval APIs
- [x] Inventory retrieval implementation
- [x] User model and password hashing
- [x] User registration implementation
- [ ] Complete registration verification
- [ ] Login and JWT authentication
- [ ] Role-based access control
- [ ] Administrative product and inventory operations
- [ ] Order and payment persistence
- [ ] Transactional order processing
- [ ] Inventory reservation lifecycle
- [ ] Idempotency and duplicate request prevention
- [ ] Concurrency correctness
- [ ] Automated integration testing and V1 release

### V2 — Distributed Transaction Engine

**Status: Planned**

- RabbitMQ message broker
- Celery background workers
- Transactional outbox pattern
- Idempotent message consumers
- Distributed transaction processing
- Retry and failure recovery mechanisms
- Reconciliation and compensating operations
- Multi-instance backend validation

### V3 — Scalability and Production Engineering

**Status: Planned**

- Redis caching
- Distributed rate limiting
- Nginx reverse proxy
- Horizontal scaling
- Database query optimization
- Load and stress testing using k6
- Structured application logging
- Prometheus and Grafana monitoring
- Docker containerization
- CI/CD automation

## Testing and Verification

I am validating functionality incrementally throughout development using Swagger UI, direct PostgreSQL queries, and database permission checks.

Current verification includes product and inventory API testing, database migration recovery, password hashing, and registration input validation.

Automated integration tests, concurrent request testing, and performance benchmarks will be introduced as the transaction processing engine develops.

## Known Limitations

- JWT authentication and authorization are not yet implemented.
- Inventory endpoints are not yet protected by RBAC.
- Default validation error responses require sanitization to prevent sensitive input exposure.
- Full registration acceptance and concurrency tests remain pending.
- Order processing and distributed infrastructure are not yet implemented.
- Performance benchmarks have not yet been conducted.

## Development Status

Transorix is currently under active development.

My immediate focus is completing the authentication and authorization module before implementing administrative operations and the core order and transaction processing engine.