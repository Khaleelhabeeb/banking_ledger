# Banking System API

A modern banking system API built with FastAPI, featuring account management, transactions, and event-driven architecture with Rococo versioning.

## Features

- **User Authentication**: JWT-based authentication with secure password hashing
- **Account Management**: Create and manage bank accounts with balance tracking
- **Transactions**: Deposit, withdrawal, and transfer operations with full audit trail
- **Event-Driven Architecture**: RabbitMQ integration for real-time event publishing
- **Rococo Versioning**: Temporal versioning for account state tracking and audit history
- **CORS Support**: Configurable cross-origin resource sharing

## Tech Stack

- **FastAPI**: Modern Python web framework
- **PostgreSQL**: Relational database with SQLAlchemy ORM
- **RabbitMQ**: Message broker for event streaming
- **Rococo**: Temporal versioning framework
- **JWT**: Secure token-based authentication
- **Pydantic**: Data validation and settings management

## Getting Started

### Prerequisites

- Python 3.9+
- PostgreSQL database
- RabbitMQ server

### Installation

1. Clone the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your database and RabbitMQ credentials
```

4. Run the application:
```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

## Configuration

Key environment variables in `.env`:

- `DATABASE_URL`: PostgreSQL connection string
- `RABBITMQ_URL`: RabbitMQ connection string
- `SECRET_KEY`: JWT secret key
- `CORS_ORIGINS`: Allowed origins (use `*` for all)

## Architecture

The application follows a layered architecture:

- **API Layer**: FastAPI endpoints and request/response handling
- **Service Layer**: Business logic and transaction orchestration
- **Repository Layer**: Data access and persistence
- **Core**: Database, authentication, messaging, and shared utilities

