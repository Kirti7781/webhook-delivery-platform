# Architecture Decision Log

## Day 1

### Decision 1: Backend Framework

Choice: FastAPI

Reason:
- Python-based backend framework.
- Automatic API documentation.
- Request validation support.
- Suitable for asynchronous APIs.

### Decision 2: Primary Database

Choice: PostgreSQL

Reason:
- Relational data model.
- ACID transactions.
- Suitable for transactional outbox implementation.

### Decision 3: Message Infrastructure

Choice: Redis Streams

Reason:
- Supports consumer groups.
- Supports message acknowledgements.
- Suitable for asynchronous delivery workers.

### Decision 4: Containerization

Choice: Docker Compose

Reason:
- Consistent local development environment.
- Easy startup of multiple infrastructure services.