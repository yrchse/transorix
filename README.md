# Transorix

**Distributed Order and Transaction Processing Engine**

## Overview

Transorix is a backend engineering project designed to explore reliable, scalable and consistent order and transaction processing.

The system aims to manage products, inventory, orders and simulated payments while addressing concurrency, data consistency and distributed system reliability.

## Objectives

- Build a modular REST API backend.
- Ensure transaction integrity and data consistency.
- Handle concurrent requests safely.
- Implement reliable distributed processing.
- Evaluate system performance and scalability.

## Development Roadmap

| Version | Focus | Status |
|---|---|---|
| V1 | Core Backend Engineering | In Progress |
| V2 | Distributed Systems Engineering | Planned |
| V3 | Scalability and Production Engineering | Planned |

## Current Technology Stack

- Python 3.13
- FastAPI
- Uvicorn
- Git

## Project Status

Currently under active development.

## Note

All payment operations in this project are simulated. No real financial transactions are performed.

## Development Progress

### V1.0 — Core Transaction Processing Engine

#### Chunk 1.1 — Project Setup (Completed)

- Initialized Git repository and GitHub integration.
- Configured Python virtual environment.
- Installed FastAPI and Uvicorn.
- Implemented the initial health-check endpoint.

#### Chunk 1.2 — Database Foundation (In Progress)

Completed:

- Configured a local PostgreSQL database.
- Established separate application and migration roles.
- Configured schema permissions following the
  principle of least privilege.
- Implemented environment-based configuration
  using Pydantic Settings.
- Protected database credentials from version control.
- Configured SQLAlchemy engine and connection pooling.
- Implemented database session factory and session
  lifecycle management.
- Successfully verified PostgreSQL connectivity
  using the restricted application role.

Pending:

- SQLAlchemy declarative base.
- Alembic migration infrastructure.
- Migration-role connectivity verification.

## Database Architecture

Application database access:

FastAPI -> SQLAlchemy Session -> SQLAlchemy Engine
        -> Psycopg -> PostgreSQL

The application uses independent database sessions
and reusable pooled connections.

Separate database roles are maintained for application
operations and schema migrations.

## Technology Stack

- Python
- FastAPI
- Uvicorn
- PostgreSQL
- SQLAlchemy
- Psycopg
- Pydantic Settings
- Alembic 
- Git and GitHub