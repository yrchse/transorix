# Transorix — Distributed Order and Transaction Processing Engine

Transorix is a backend engineering project designed to process orders, manage inventory and coordinate transactions with an emphasis on transactional correctness, concurrency control, data consistency and reliable distributed execution.

The system is developed incrementally, starting with a PostgreSQL-backed transactional core and progressing toward asynchronous processing, horizontal scalability, fault tolerance and operational observability.

Transorix operates as an API-driven backend platform, independent of any dedicated frontend application.

**Current Version:** V1 — Core Transaction Processing Engine  
**Development Status:** In active development

The database foundation, catalog initialization and database-backed product retrieval APIs are currently implemented.

---

## Table of Contents

- [Project Objectives](#project-objectives)
- [System Capabilities](#system-capabilities)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Repository Structure](#repository-structure)
- [Component Responsibilities](#component-responsibilities)
- [Database Design](#database-design)
- [Database Access and Security](#database-access-and-security)
- [Database Migration Management](#database-migration-management)
- [Development Data Seeding](#development-data-seeding)
- [Local Development Setup](#local-development-setup)
- [API Reference](#api-reference)
- [Request Execution Lifecycle](#request-execution-lifecycle)
- [Validation and Testing](#validation-and-testing)
- [Engineering Decisions](#engineering-decisions)
- [Development Roadmap](#development-roadmap)

---

## Project Objectives

Transorix focuses on the engineering challenges involved in building reliable transaction processing systems.

The primary objectives are:

- Maintain database consistency across related business operations.
- Prevent inventory overselling under concurrent requests.
- Ensure transactional atomicity during order processing.
- Prevent duplicate processing through idempotency.
- Separate API contracts, business logic and persistence operations.
- Implement reliable asynchronous transaction processing.
- Support recovery from partial failures.
- Enable horizontal scalability and performance optimization.
- Establish reproducible development and deployment environments.
- Maintain clear database permissions and controlled access.

The system prioritizes correctness before introducing distributed execution and performance optimizations.

---

## System Capabilities

### Implemented

- FastAPI application with modular API routing.
- PostgreSQL database connectivity.
- SQLAlchemy ORM and SQL execution.
- Database connection pooling.
- Request-scoped database sessions.
- Environment-based configuration management.
- Separate application and migration database roles.
- Shared SQLAlchemy declarative metadata.
- Alembic-managed database migrations.
- Product catalog and inventory database models.
- Database-enforced primary keys, foreign keys and constraints.
- Transactional development data seeding.
- Duplicate prevention during catalog initialization.
- Preservation of existing inventory quantities during repeated seeding.
- Repository-based product retrieval.
- Active-product filtering.
- Deterministic product ordering.
- Pydantic response validation and serialization.
- HTTP exception handling.
- Exact decimal representation of monetary values.
- Interactive API documentation through Swagger UI.

### Planned

- Administrative product management.
- Inventory replenishment and stock movement tracking.
- Authentication and role-based authorization.
- Order creation and order item management.
- Inventory reservation, confirmation and release.
- Simulated payment processing.
- Concurrent transaction handling.
- Idempotent request processing.
- Distributed task execution.
- Transactional outbox pattern.
- Message-based communication.
- Retry mechanisms and failure recovery.
- Caching and rate limiting.
- Load balancing and horizontal scalability.
- Automated testing and performance benchmarking.
- Containerization and CI/CD.
- Monitoring and operational observability.

---

## Technology Stack

### Current Stack

| Category | Technology |
|---|---|
| Programming Language | Python 3.13 |
| Backend Framework | FastAPI |
| ASGI Server | Uvicorn |
| Relational Database | PostgreSQL |
| ORM and SQL Toolkit | SQLAlchemy |
| PostgreSQL Driver | Psycopg |
| Data Validation | Pydantic |
| Configuration Management | Pydantic Settings |
| Database Migrations | Alembic |
| API Architecture | REST |
| Data Interchange Format | JSON |
| API Documentation | OpenAPI and Swagger UI |
| Version Control | Git |
| Repository Hosting | GitHub |

Python dependency versions are maintained in `requirements.txt`.

### Planned Infrastructure

| Category | Technology |
|---|---|
| Message Broker | RabbitMQ |
| Background Task Processing | Celery |
| Distributed Cache | Redis |
| Reverse Proxy and Load Balancing | Nginx |
| Automated Testing | pytest |
| Performance Testing | k6 |
| Metrics Collection | Prometheus |
| Visualization | Grafana |
| Containerization | Docker |
| Container Orchestration | Docker Compose |
| CI/CD | GitHub Actions |

Planned technologies will be introduced during subsequent development milestones.

---

## System Architecture

### Architectural Approach

The current implementation follows a modular monolithic architecture.

Application components are organized according to their responsibilities, establishing clear boundaries between HTTP request handling, response validation, database queries, persistence models and infrastructure configuration.

Future development will introduce a dedicated business service layer and distributed processing components.

### Current Application Architecture

```mermaid
flowchart TD
    Client[Client / Swagger UI]
    Main[app/main.py]
    Routes[app/routes/products.py]
    Repository[app/repositories/product.py]
    Schema[app/schemas/product.py]
    Session[app/db/session.py]
    Model[app/models/product.py]
    Database[(PostgreSQL)]
    Response[FastAPI Response Processing]

    Client -->|HTTP Request| Main
    Main -->|Registered Router| Routes

    Session -->|Database Session| Routes
    Routes -->|Function Call and Session| Repository
    Model -->|ORM Mapping| Repository

    Repository -->|SQL Query| Database
    Database -->|Database Records| Repository
    Repository -->|Product Objects| Routes

    Routes -->|Returned Objects| Response
    Schema -->|Response Contract| Response
    Response -->|JSON Response| Client
```

### Database Infrastructure Architecture

```mermaid
flowchart TD
    Env[Environment Variables / .env]
    Config[app/core/config.py]

    Env --> Config

    Config -->|Application Credentials| Session[app/db/session.py]
    Config -->|Migration Credentials| Migration[migrations/env.py]
    Config -->|Migration Credentials| Seed[scripts/seed_data.py]

    Base[app/db/base.py]

    Base -->|Shared Base Class| Product[app/models/product.py]
    Base -->|Shared Base Class| Inventory[app/models/inventory.py]

    Product -->|Table Definition| Metadata[Base.metadata]
    Inventory -->|Table Definition| Metadata

    Metadata -->|Target Schema| Migration

    Migration --> Alembic[Alembic]
    Alembic -->|Schema Migrations| Database[(PostgreSQL)]
    Database -->|Schema Inspection| Alembic

    Session -->|Application Database Operations| Database
    Seed -->|Transactional Data Initialization| Database

    Database --> Products[(products)]
    Database --> Stock[(inventory)]
```

Database migrations, development data initialization and application operations use separate execution paths.

The migration environment compares SQLAlchemy model metadata against the existing PostgreSQL schema. Application repositories use ORM models and database sessions to perform runtime queries.

### Planned Distributed Architecture

The following architecture represents the intended system after the completion of subsequent development versions.

```mermaid
flowchart TD
    Client[API Clients]
    Nginx[Nginx Load Balancer]

    Client --> Nginx

    Nginx --> API1[FastAPI Instance 1]
    Nginx --> API2[FastAPI Instance 2]

    API1 --> Services[Business Service Layer]
    API2 --> Services

    Services <-->|Cache and Rate Limiting| Redis[(Redis)]
    Services --> Repositories[Repository Layer]

    Repositories --> Database[(PostgreSQL)]

    Database --> Outbox[Transactional Outbox Publisher]
    Outbox --> RabbitMQ[RabbitMQ Message Broker]
    RabbitMQ --> Workers[Celery Workers]

    Workers --> WorkerServices[Background Processing Services]
    WorkerServices --> Repositories

    API1 --> Metrics[Prometheus]
    API2 --> Metrics
    Workers --> Metrics

    Metrics --> Grafana[Grafana Dashboards]
```

Distributed processing, caching, load balancing and observability components are planned capabilities and are not part of the current runtime.

---

## Repository Structure

```text
transorix/
│
├── app/
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── session.py
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── product.py
│   │   └── inventory.py
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── product.py
│   │
│   ├── repositories/
│   │   ├── __init__.py
│   │   └── product.py
│   │
│   ├── routes/
│   │   ├── __init__.py
│   │   └── products.py
│   │
│   └── main.py
│
├── migrations/
│   ├── versions/
│   │   └── 387680a083be_create_products_and_inventory_tables.py
│   ├── env.py
│   ├── script.py.mako
│   └── README
│
├── scripts/
│   ├── __init__.py
│   └── seed_data.py
│
├── .env.example
├── .gitignore
├── alembic.ini
├── requirements.txt
└── README.md
```

The local environment configuration and Python virtual environment are excluded from version control.

---

## Component Responsibilities

| Component | Responsibility |
|---|---|
| `app/main.py` | FastAPI application initialization and router registration |
| `app/core/config.py` | Environment-based application and migration configuration |
| `app/db/base.py` | Shared SQLAlchemy declarative base and model metadata |
| `app/db/session.py` | Database engine, connection pool and session lifecycle |
| `app/models/product.py` | Product table definition and ORM mapping |
| `app/models/inventory.py` | Inventory table definition and ORM mapping |
| `app/schemas/product.py` | Product API response validation and serialization |
| `app/repositories/product.py` | Product database query operations |
| `app/routes/products.py` | Product HTTP endpoints and exception handling |
| `migrations/env.py` | Alembic database connectivity and target metadata configuration |
| `migrations/versions/` | Version-controlled database schema revisions |
| `scripts/seed_data.py` | Transactional development catalog initialization |
| `alembic.ini` | Alembic configuration |
| `.env.example` | Environment configuration template |
| `requirements.txt` | Python dependency definitions |

### Configuration Layer

The configuration layer provides separate settings classes for application operations and database migrations.

- `AppSettings`
- `MigrationSettings`

Database connection URLs are loaded from environment variables or a local `.env` file.

Sensitive configuration values are represented using Pydantic `SecretStr` to reduce accidental exposure in ordinary string representations.

### Database Infrastructure Layer

The database infrastructure layer manages:

- SQLAlchemy engine initialization.
- Database connection pooling.
- Session creation.
- Connection validation through `pool_pre_ping`.
- Request-scoped session lifecycle.
- Shared declarative model metadata.

The application engine is shared within each application process.

Individual API requests receive their own database sessions through FastAPI dependency injection.

Database sessions are not shared concurrently between independent requests.

### Model Layer

The model layer defines relational database structures using SQLAlchemy ORM.

All models inherit from a shared declarative `Base` class.

SQLAlchemy registers model mappings and table definitions in the associated registry and metadata when model modules are imported.

The metadata provides Alembic with a centralized representation of the expected database schema.

### Schema Layer

The schema layer defines API data contracts independently of database models.

Pydantic schemas provide:

- Field validation.
- Type enforcement and conversion.
- ORM attribute extraction.
- Response serialization.
- OpenAPI schema generation.
- Controlled exposure of database fields.

The current product response schema exposes only the public catalog fields required by the product API.

### Repository Layer

The repository layer encapsulates database query operations.

The current product repository provides:

- `get_products()`
- `get_product_by_id()`

Repository functions receive database sessions from their callers.

They do not create independent database engines or manage HTTP responses.

Transaction ownership remains outside the repository layer, allowing future business services to coordinate multiple database operations within a single transaction.

### API Layer

The API layer manages:

- HTTP endpoint definitions.
- Request parameter extraction.
- Database dependency resolution.
- Repository invocation.
- Response model declaration.
- HTTP exception handling.

Product endpoints are grouped using FastAPI `APIRouter` and registered with the application through `main.py`.

### Business Service Layer

The business service layer is planned for upcoming development milestones.

It will coordinate:

- Order processing.
- Inventory reservation.
- Inventory release and confirmation.
- Payment state transitions.
- Idempotency.
- Transaction boundaries.
- Concurrency control.

Simple read-only catalog endpoints currently invoke repository functions directly.

---

## Database Design

The initial relational schema consists of two business tables:

- `products`
- `inventory`

Alembic separately maintains the `alembic_version` table for schema revision tracking.

### Entity Relationship Diagram

```mermaid
erDiagram
    PRODUCTS ||--o| INVENTORY : has

    PRODUCTS {
        int id PK
        varchar sku UK
        varchar name
        numeric price
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    INVENTORY {
        int product_id PK,FK
        int available_quantity
        int reserved_quantity
    }
```

### Products Table

The `products` table stores product identity, catalog information and monetary values.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| `id` | INTEGER | Primary key, database-generated |
| `sku` | VARCHAR(50) | Unique, not null |
| `name` | VARCHAR(150) | Not null |
| `price` | NUMERIC(12,2) | Not null, greater than zero |
| `is_active` | BOOLEAN | Not null, defaults to true |
| `created_at` | TIMESTAMP WITH TIME ZONE | Not null, defaults to current timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | Not null, defaults to current timestamp |

#### Product Constraints

- Every product has a unique identifier.
- SKU values must be unique.
- Product names cannot be null.
- Product prices must be greater than zero.
- Product activation status must be explicitly represented.

The `is_active` field represents product availability within the public catalog. It does not represent available inventory quantity.

The `updated_at` field uses a SQLAlchemy-managed update expression. A database-wide timestamp update trigger is not currently implemented.

### Inventory Table

The `inventory` table maintains available and reserved stock quantities associated with products.

| Column | PostgreSQL Type | Constraints |
|---|---|---|
| `product_id` | INTEGER | Primary key, foreign key |
| `available_quantity` | INTEGER | Not null, non-negative, defaults to zero |
| `reserved_quantity` | INTEGER | Not null, non-negative, defaults to zero |

#### Inventory Constraints

- Inventory records must reference existing products.
- A product can have at most one inventory record.
- Available inventory cannot become negative.
- Reserved inventory cannot become negative.

The primary key and foreign key relationship prevents duplicate inventory records for the same product.

The database schema permits a product without an inventory record. Catalog initialization creates corresponding inventory records for all seeded products.

### Inventory Quantity Model

Inventory is represented through two independent quantities:

| Quantity | Description |
|---|---|
| `available_quantity` | Stock available for new reservations |
| `reserved_quantity` | Stock allocated to pending transactions |

Future reservation operations will transfer quantities from available inventory to reserved inventory within controlled database transactions.

The existing constraints establish foundational data integrity but do not independently guarantee concurrency-safe reservation behavior.

### Planned Database Entities

| Entity | Responsibility |
|---|---|
| `orders` | Order identity and lifecycle |
| `order_items` | Products, quantities and purchase-time prices |
| `payments` | Simulated payment transactions and payment states |
| `idempotency_keys` | Duplicate request prevention and request tracking |
| Inventory movement records | Inventory changes and operational traceability |
| `outbox_events` | Reliable asynchronous event publication |

Additional database entities and relationships will be introduced through version-controlled migrations.

---

## Database Access and Security

Transorix separates database administration from runtime application operations.

### Database Roles

| Role | Responsibility |
|---|---|
| `postgres` | Initial database administration and provisioning |
| `transorix_migrator` | Schema migrations and authorized development data initialization |
| `transorix_app` | Runtime application database operations |

Both project-specific roles are non-superuser login roles.

### Current Database Permissions

| Operation | Application Role | Migration Role |
|---|---|---|
| Connect to database | Allowed | Allowed |
| Access public schema | Allowed | Allowed |
| Create tables | Not allowed | Allowed |
| Modify owned table structures | Not allowed | Allowed |
| Retrieve products | Allowed | Allowed |
| Insert products | Not allowed | Allowed |
| Update products | Not allowed | Allowed |
| Retrieve inventory | Allowed | Allowed |
| Insert inventory records | Not allowed | Allowed |
| Update inventory quantities | Allowed | Allowed |

Application permissions are granted according to currently implemented and planned business operations.

Additional privileges will be introduced through reviewed database migrations when required.

### Security Principles

- Database credentials are not hardcoded.
- Environment configuration is excluded from version control.
- Runtime database access uses restricted privileges.
- Database migrations use a separate authorized role.
- SQL statements use parameter binding.
- Database constraints provide persistence-level integrity.
- Development seeding uses an independent database engine.

Database authorization is distinct from application-level authentication and authorization.

Administrative and customer permissions will be enforced through API-level authorization mechanisms in future development milestones.

For production deployment, migration and provisioning credentials must remain isolated from the runtime application environment.

---

## Database Migration Management

Database schema evolution is managed using Alembic.

SQLAlchemy models define the expected relational schema, while Alembic maintains the version history of applied schema changes.

### Migration Workflow

```mermaid
flowchart TD
    Models[SQLAlchemy Models]
    Metadata[Base.metadata]
    Existing[(Existing PostgreSQL Schema)]
    Compare[Alembic Autogeneration]
    Revision[Generated Migration Revision]
    Review[Migration Review]
    Upgrade[Apply Migration]
    Updated[(Updated PostgreSQL Schema)]

    Models --> Metadata
    Metadata --> Compare
    Existing -->|Schema Reflection| Compare

    Compare --> Revision
    Revision --> Review
    Review --> Upgrade
    Upgrade --> Updated
```

### Migration History

| Revision | Description |
|---|---|
| `387680a083be` | Create product and inventory tables, constraints and application-role permissions |

### Generate a Migration

```powershell
alembic revision --autogenerate -m "describe schema change"
```

### Apply Migrations

```powershell
alembic upgrade head
```

### Inspect Current Revision

```powershell
alembic current
```

### View Migration History

```powershell
alembic history
```

Automatically generated revisions must be reviewed before execution.

Alembic autogeneration compares the current database schema with SQLAlchemy metadata but does not automatically detect every possible schema change.

---

## Development Data Seeding

The development catalog is initialized through:

```text
scripts/seed_data.py
```

The seed utility populates the existing product and inventory tables with simulated business data.

It is independent of the FastAPI application lifecycle.

### Initial Dataset

| SKU | Product | Price (INR) | Available Quantity |
|---|---|---:|---:|
| PRD-001 | Keyboard | 1500.00 | 500 |
| PRD-002 | Mouse | 800.00 | 800 |
| PRD-003 | Monitor | 9500.00 | 600 |
| PRD-004 | Laptop | 55000.00 | 500 |
| PRD-005 | Headphones | 2500.00 | 750 |
| PRD-006 | Webcam | 3000.00 | 650 |
| PRD-007 | SSD | 4500.00 | 900 |
| PRD-008 | USB Hub | 1200.00 | 1000 |
| PRD-009 | Microphone | 3500.00 | 550 |
| PRD-010 | Power Bank | 2000.00 | 850 |

All reserved quantities are initially zero.

### Seeding Architecture

```mermaid
flowchart TD
    Config[MigrationSettings]
    Dataset[Initial Product Dataset]
    Seed[scripts/seed_data.py]
    Engine[Independent SQLAlchemy Engine]
    Transaction[Database Transaction]
    ProductInsert[Insert Product]
    ProductID[Retrieve Product ID]
    InventoryInsert[Insert Inventory]
    Commit[Commit Transaction]
    Rollback[Rollback Transaction]
    Database[(PostgreSQL)]

    Config --> Seed
    Dataset --> Seed
    Seed --> Engine
    Engine --> Transaction
    Transaction --> ProductInsert
    ProductInsert --> ProductID
    ProductID --> InventoryInsert

    InventoryInsert -->|All Products Processed Successfully| Commit
    Transaction -->|Exception| Rollback

    Commit --> Database
```

### Seeding Characteristics

#### Transactional Atomicity

Product and inventory insertion operations execute within a single database transaction.

Successful execution commits the transaction. An exception during transaction execution causes the current transaction to roll back.

#### Duplicate Prevention

PostgreSQL conflict handling prevents duplicate product and inventory records.

The product SKU and inventory product identifier act as conflict targets.

Repeated execution does not overwrite existing product information or inventory quantities.

A missing inventory record for a seeded product can be initialized during subsequent execution.

#### Parameterized SQL

SQL statements use named parameters rather than dynamically concatenated values.

#### Independent Database Connectivity

The utility uses a dedicated SQLAlchemy engine with migration credentials.

`NullPool` is used because the utility performs a short-lived database operation rather than continuously serving application requests.

#### Environment Safeguards

The script restricts execution to a loopback host and the configured development database name, `transorix_db`.

This provides a basic local safety mechanism but does not replace proper environment isolation.

### Execute Data Seeding

```powershell
python -m scripts.seed_data
```

The seed utility is intended for development initialization and must not execute automatically during production application startup.

---

## Local Development Setup

### Prerequisites

- Python 3.13
- PostgreSQL
- Git
- PowerShell or an equivalent terminal environment

### 1. Create a Virtual Environment

Execute from the repository root:

```powershell
py -3.13 -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Create Database Roles

Connect to PostgreSQL using an administrative account.

```sql
CREATE ROLE transorix_app LOGIN;

CREATE ROLE transorix_migrator LOGIN;
```

Set passwords interactively using `psql`:

```text
\password transorix_app
\password transorix_migrator
```

### 4. Create the Database

```sql
CREATE DATABASE transorix_db;
```

Grant database connectivity:

```sql
GRANT CONNECT ON DATABASE transorix_db
TO transorix_app, transorix_migrator;
```

Connect to the database:

```text
\connect transorix_db
```

Configure schema-level permissions:

```sql
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

GRANT USAGE ON SCHEMA public
TO transorix_app;

GRANT USAGE, CREATE ON SCHEMA public
TO transorix_migrator;
```

Table-specific application permissions are applied through Alembic migrations.

Database and role creation should be performed only during initial environment provisioning.

### 5. Configure Environment Variables

Create the local environment file using the configuration template.

```powershell
Copy-Item .env.example .env
```

Configure the database connection URLs:

```dotenv
DATABASE_URL=postgresql+psycopg://transorix_app:APP_PASSWORD@localhost:5432/transorix_db

MIGRATION_DATABASE_URL=postgresql+psycopg://transorix_migrator:MIGRATOR_PASSWORD@localhost:5432/transorix_db
```

Replace the password placeholders with the appropriate local credentials.

Reserved characters in database passwords must be URL-encoded when included in connection URLs.

### 6. Apply Database Migrations

```powershell
alembic upgrade head
```

Verify the applied revision:

```powershell
alembic current
```

### 7. Initialize Development Data

```powershell
python -m scripts.seed_data
```

### 8. Start the Application

```powershell
python -m uvicorn app.main:app --reload
```

Interactive API documentation:

http://127.0.0.1:8000/docs

The reload option is intended for local development.

---

## API Reference

The current API exposes read-only product catalog operations using REST and JSON.

### Available Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/products` | Retrieve all active products |
| GET | `/products/{product_id}` | Retrieve a specific active product |

Authentication is not required for the current public catalog endpoints.

### GET /products

Retrieves all active products from the database, ordered by product identifier.

#### Response Status

```text
200 OK
```

#### Example Response

```json
[
    {
        "id": 1,
        "sku": "PRD-001",
        "name": "Keyboard",
        "price": "1500.00"
    },
    {
        "id": 2,
        "sku": "PRD-002",
        "name": "Mouse",
        "price": "800.00"
    },
    {
        "id": 3,
        "sku": "PRD-003",
        "name": "Monitor",
        "price": "9500.00"
    }
]
```

Only active products are included in the response.

An empty active catalog returns an empty JSON array with HTTP status `200 OK`.

Pagination is not currently implemented.

### GET /products/{product_id}

Retrieves an individual active product using its database-generated identifier.

#### Path Parameters

| Parameter | Type | Required |
|---|---|---|
| `product_id` | Integer | Yes |

#### Successful Response

```text
200 OK
```

```json
{
    "id": 1,
    "sku": "PRD-001",
    "name": "Keyboard",
    "price": "1500.00"
}
```

#### Product Not Found

```text
404 Not Found
```

```json
{
    "detail": "Product not found"
}
```

A nonexistent or inactive product returns HTTP status `404`.

Invalid non-integer path parameters return HTTP status `422` through FastAPI request validation.

Example identifiers are illustrative and may vary depending on database-generated values.

### Product Response Contract

| Field | JSON Type | Description |
|---|---|---|
| `id` | Integer | Unique product identifier |
| `sku` | String | Unique stock keeping unit |
| `name` | String | Product display name |
| `price` | String | Exact decimal monetary amount |

### Monetary Value Representation

Product prices use PostgreSQL `NUMERIC(12,2)` and Python `Decimal`.

Pydantic serializes decimal values as JSON strings, preserving their exact decimal representation at the API boundary.

```text
PostgreSQL NUMERIC
        ↓
Python Decimal
        ↓
Pydantic Response Schema
        ↓
JSON Decimal String
```

This avoids unnecessary conversion to binary floating-point values during response serialization.

Consumers performing monetary calculations should use decimal-aware arithmetic.

The development catalog assumes a single currency, INR. Currency is not currently represented as a separate database or API field.

### HTTP Status Codes

| Status Code | Description |
|---|---|
| `200 OK` | Successful product retrieval |
| `404 Not Found` | Product does not exist or is inactive |
| `422 Unprocessable Entity` | Invalid request parameter |
| `500 Internal Server Error` | Unexpected server-side failure |

---

## Request Execution Lifecycle

### Application Initialization

When the application starts:

1. Application configuration is loaded.
2. The SQLAlchemy engine and session factory are initialized.
3. Product models and response schemas are imported.
4. Product routes are registered with FastAPI.
5. Uvicorn serves the application.

The SQLAlchemy engine establishes database connections as required by database operations.

### Product Retrieval

```mermaid
sequenceDiagram
    participant C as API Client
    participant F as FastAPI
    participant S as Database Dependency
    participant R as Product Route
    participant Q as Product Repository
    participant D as PostgreSQL
    participant P as Response Schema

    C->>F: GET /products
    F->>S: Resolve get_db()
    S-->>F: Database Session
    F->>R: Invoke Endpoint
    R->>Q: get_products(db)
    Q->>D: SELECT Active Products
    D-->>Q: Database Records
    Q-->>R: Product Objects
    R-->>F: Product Objects
    F->>P: Validate and Serialize Response
    P-->>F: Response Data
    F-->>C: HTTP 200 JSON Response
    F->>S: Finalize Session Dependency
```

The session dependency manages database session creation and cleanup.

The repository constructs and executes SQLAlchemy queries without owning transaction boundaries.

FastAPI validates and serializes the returned objects using the declared Pydantic response model.

---

## Validation and Testing

The current implementation has been manually exercised through PostgreSQL queries and Swagger UI.

Automated regression testing and dedicated test database infrastructure are planned.

### Database Verification

Verify product records:

```sql
SELECT *
FROM products
ORDER BY id;
```

Verify inventory records:

```sql
SELECT *
FROM inventory
ORDER BY product_id;
```

Verify record counts:

```sql
SELECT COUNT(*)
FROM products;

SELECT COUNT(*)
FROM inventory;
```

A newly migrated and seeded development database is expected to contain ten product records and ten inventory records.

### Product and Inventory Relationship Verification

```sql
SELECT
    p.id,
    p.sku,
    p.name,
    p.price,
    i.available_quantity,
    i.reserved_quantity
FROM products AS p
JOIN inventory AS i
    ON p.id = i.product_id
ORDER BY p.id;
```

### Duplicate Prevention Verification

Execute the development seed utility multiple times:

```powershell
python -m scripts.seed_data
```

Repeated execution against an unchanged catalog is expected to preserve:

- Product record counts.
- Inventory record counts.
- Existing product information.
- Existing inventory quantities.

### API Verification Scenarios

| Scenario | Expected Result |
|---|---|
| Retrieve all active products | HTTP 200 |
| Retrieve an existing active product | HTTP 200 |
| Retrieve a nonexistent product | HTTP 404 |
| Retrieve an inactive product | HTTP 404 |
| Supply a non-integer product identifier | HTTP 422 |
| Retrieve an empty active catalog | HTTP 200 with empty array |
| Inspect price serialization | Exact decimal string |

### Database Regression Scenarios

| Scenario | Expected Result |
|---|---|
| Insert a duplicate SKU through the seed utility | Duplicate insertion skipped |
| Re-run development seeding | No duplicate records |
| Re-run seeding after inventory changes | Existing quantities preserved |
| Insert negative available inventory | Database constraint violation |
| Insert negative reserved inventory | Database constraint violation |
| Insert inventory for a nonexistent product | Foreign key violation |
| Fail during seed transaction | Transaction rollback |

These scenarios define expected behavior and future regression coverage. Failure-injection and destructive database tests should execute against an isolated test environment.

### Planned Automated Testing

Future testing infrastructure will cover:

- Unit testing.
- Repository integration testing.
- API integration testing.
- Transaction rollback testing.
- Concurrent inventory reservation testing.
- Idempotency race-condition testing.
- Payment failure simulation.
- Distributed worker recovery.
- Load and stress testing.

No automated test coverage percentage, throughput benchmark or latency measurement is currently claimed.

---

## Engineering Decisions

### Modular Architecture

Application components are separated into configuration, infrastructure, persistence, repository, schema and API layers.

This organization supports independent component evolution and reduces coupling between HTTP interfaces and database operations.

### PostgreSQL as Authoritative Storage

PostgreSQL provides relational integrity, transaction management, concurrency control and database-enforced constraints.

The database remains the authoritative source of product, inventory and transaction state.

### Shared Declarative Metadata

A shared SQLAlchemy declarative base centralizes model metadata.

This enables consistent ORM mapping, foreign key resolution and schema migration configuration.

### Explicit Database Migrations

Database schema changes are maintained as version-controlled Alembic revisions rather than automatic application-startup table creation.

This provides reviewable and reproducible schema evolution.

### Restricted Runtime Database Access

Application operations use a restricted database role.

Schema administration and development data initialization use separate authorized credentials.

### Request-Scoped Database Sessions

Database sessions are supplied through FastAPI dependency injection.

Repository functions operate on supplied sessions, allowing future service-layer operations to coordinate multiple queries within shared transaction boundaries.

### Transactional Data Initialization

Development catalog initialization uses a single database transaction and conflict-aware insertion.

This supports reproducible development environments without unnecessary data duplication or inventory resets.

### Exact Monetary Representation

Product prices use fixed-precision database values and Python decimal arithmetic.

The API exposes decimal strings to preserve monetary precision across serialization boundaries.

### Explicit API Contracts

Pydantic schemas separate publicly exposed API data from internal database models.

This prevents the API response structure from being directly coupled to all persistence fields.

### REST and JSON

REST and JSON provide a standardized interface for application consumers.

Alternative interfaces, including GraphQL and WebSocket-based communication, may be evaluated after the completion of the core development roadmap.

### Correctness Before Scalability

Transactional correctness, concurrency safety and failure handling are established before introducing distributed execution.

Caching and horizontal scaling will be introduced only after the underlying business operations have defined consistency guarantees.

---

## Development Roadmap

### V1 — Core Transaction Processing Engine

**Status: In Progress**

Establish a reliable single-instance transactional backend.

#### Infrastructure and Database Foundation

- [x] Project initialization
- [x] Python virtual environment
- [x] FastAPI application initialization
- [x] PostgreSQL configuration
- [x] Database role separation
- [x] Environment-based configuration
- [x] SQLAlchemy engine and sessions
- [x] Shared declarative base
- [x] Alembic migration infrastructure

#### Product and Inventory Foundation

- [x] Product model
- [x] Inventory model
- [x] Database constraints
- [x] Initial database migration
- [x] Application-role table permissions
- [x] Transactional development data seeding

#### Product API

- [x] Product response schema
- [x] Product repository
- [x] Product retrieval endpoints
- [x] Active-product filtering
- [x] Router registration
- [x] Manual API testing
- [ ] Automated repository and API regression tests
- [ ] Pagination and bounded catalog retrieval

#### Administrative Operations

- [ ] Focused authentication
- [ ] Role-based access control
- [ ] Product creation
- [ ] Product modification
- [ ] Product activation and deactivation
- [ ] Inventory replenishment
- [ ] Inventory movement tracking

#### Transaction Processing

- [ ] Order and order item models
- [ ] Payment models
- [ ] Idempotency persistence
- [ ] Order request validation
- [ ] Order creation service
- [ ] Inventory reservation
- [ ] Inventory release
- [ ] Inventory confirmation
- [ ] Simulated payment processing
- [ ] Order lifecycle management

#### Concurrency and Reliability

- [ ] Atomic stock updates
- [ ] Conditional database updates
- [ ] Concurrent reservation handling
- [ ] Consistent lock ordering
- [ ] Multi-product transaction handling
- [ ] Duplicate request prevention
- [ ] Idempotency race-condition handling
- [ ] Transaction rollback verification
- [ ] Automated integration testing
- [ ] Isolated test database infrastructure

---

### V2 — Distributed Transaction Engine

**Status: Planned**

Extend the transactional core to support reliable asynchronous and multi-instance execution.

#### Planned Capabilities

- [ ] RabbitMQ integration
- [ ] Celery worker infrastructure
- [ ] Asynchronous transaction processing
- [ ] Transactional outbox implementation
- [ ] Reliable event publication
- [ ] Idempotent message consumers
- [ ] Retry policies
- [ ] Failed-task handling
- [ ] Duplicate message handling
- [ ] Order and payment reconciliation
- [ ] Compensating operations
- [ ] Worker failure recovery
- [ ] Multiple application instances
- [ ] Distributed integration testing
- [ ] Failure-injection testing

---

### V3 — Scalability and Production Engineering

**Status: Planned**

Improve system scalability, performance, observability and deployment reproducibility.

#### Planned Capabilities

- [ ] Redis integration
- [ ] Product catalog caching
- [ ] Cache invalidation
- [ ] Distributed rate limiting
- [ ] Nginx reverse proxy
- [ ] Application load balancing
- [ ] Horizontal scaling
- [ ] Database indexing
- [ ] SQL query-plan analysis
- [ ] Connection pool optimization
- [ ] k6 load testing
- [ ] Throughput measurement
- [ ] Latency benchmarking
- [ ] Prometheus metrics
- [ ] Grafana dashboards
- [ ] Structured application logging
- [ ] Docker containerization
- [ ] Docker Compose environments
- [ ] GitHub Actions CI/CD
- [ ] Deployment documentation

---

### Optional Extensions

The following capabilities may be evaluated after completion of the primary development roadmap:

- GraphQL-based query interfaces.
- WebSocket-based transaction status notifications.
- Additional service-to-service communication protocols.
- Cloud deployment and infrastructure automation.

These extensions are independent of the current implementation scope.

---

## Project Scope

Transorix is focused on backend transaction processing and distributed system engineering.

The system is not intended to implement a complete e-commerce storefront, dedicated administrative frontend or real financial payment gateway.

Product and inventory data are simulated for development and validation purposes. Payment processing will use controlled simulation rather than real monetary transactions.

The current implementation establishes the database infrastructure and product catalog API required for subsequent transaction processing modules.

Distributed execution, production-scale performance and high-availability guarantees remain future engineering milestones.