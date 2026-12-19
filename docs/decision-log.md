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

---

## Day 2 — Database Schema and Migrations

### Decision 5: ORM

Choice: SQLAlchemy ORM

Reason:
- Provides structured database models.
- Simplifies database queries and transaction handling.
- Integrates with Alembic.

### Decision 6: Primary Key Strategy

Choice: UUID primary keys.

Reason:
- Non-sequential identifiers.
- Suitable for a multi-tenant system.
- Avoids exposing easily guessable sequential IDs.

### Decision 7: API Key Storage

Choice: Store SHA-256 hashes of API keys.

Reason:
- Raw API keys should not be stored in the database.
- A database leak should not directly expose usable credentials.

### Decision 8: Endpoint Secret Storage

Choice: Reserve an encrypted field for endpoint signing secrets.

Reason:
- HMAC signing requires access to the original secret.
- Hashing is unsuitable because the secret must be retrieved for signing.
- Actual encryption will be implemented in a later development stage.

### Decision 9: Idempotency Constraint

Choice: Unique constraint on `(tenant_id, idempotency_key)`.

Reason:
- Prevents duplicate event creation for the same tenant and idempotency key.

### Decision 10: Delivery Uniqueness

Choice: Unique constraint on `(event_id, endpoint_id)`.

Reason:
- Prevents duplicate delivery records for the same event and endpoint.

### Decision 11: Transactional Outbox

Choice: Dedicated outbox table with a unique constraint on `delivery_id`.

Reason:
- Coordinates database persistence and asynchronous message publishing.
- Allows a relay to publish pending delivery IDs to Redis Streams.
- Helps prevent the dual-write problem.

### Decision 12: Schema Migrations

Choice: Alembic.

Reason:
- Tracks database schema versions.
- Makes schema changes reproducible.
- Supports controlled upgrades and downgrades.

### Decision 13: Structured Data

Choice: PostgreSQL JSON columns through SQLAlchemy JSON.

Reason:
- Event payloads, audit details, and endpoint subscriptions have flexible structures.
- JSONB can be considered later if query or indexing requirements justify it.

### Day 2 Follow-up Risks
- Audit logs currently cascade when a tenant is deleted. Retention policy needs review.
- Endpoint and delivery deletion behavior must preserve operational history.
- Endpoint secrets are not yet encrypted in the current implementation.

## Day 3 — Tenant Creation and Authentication

### Decision 14: API Key Generation

Choice: Python `secrets.token_urlsafe(32)` with the `wh_live_` prefix.

Reason:
- Uses cryptographically secure randomness.
- Produces high-entropy credentials.

### Decision 15: API Key Hashing

Choice: SHA-256 for API key hashing.

Reason:
- API keys are randomly generated with high entropy.
- Storing only their hashes prevents direct credential exposure in the database.

### Decision 16: One-Time Key Disclosure

Choice: Return the raw API key only in the tenant creation response.

Reason:
- The database stores only the hash.
- Users must save the key securely when it is first generated.

### Decision 17: Authentication Mechanism

Choice: HTTP Bearer authentication through FastAPI dependencies.

Reason:
- Provides a standard way to transmit API credentials.
- Centralizes tenant authentication.
- Allows protected routes to reuse the authenticated tenant context.

### Decision 18: Tenant Resolution

Choice: Resolve the tenant from the authenticated API key record.

Reason:
- Prevents clients from selecting arbitrary tenant IDs.
- Establishes tenant context from verified credentials.

### Decision 19: Invalid and Revoked Keys

Choice: Reject invalid and revoked API keys with HTTP 401.

Reason:
- Revoked credentials must no longer authorize requests.
- Authentication failures should not expose sensitive database information.

### Day 3 Follow-up Risks
- Tenant registration is currently unauthenticated and needs production access controls.
- API key rotation and revocation workflows need to be completed and tested.

## Day 4 — Endpoint Management and Tenant Isolation

### Decision 20: Endpoint Ownership

Choice: Associate every endpoint with a tenant ID.

Reason:
- Each tenant manages only its own webhook endpoints.
- Tenant ownership is enforced through authenticated request context.

### Decision 21: Event Subscriptions

Choice: Store subscribed event types as a JSON list.

Reason:
- Allows endpoints to subscribe to multiple event types.
- Supports flexible subscription configuration.

### Decision 22: URL Validation

Choice: Use Pydantic `HttpUrl` for endpoint URL validation.

Reason:
- Validates URL structure at the API boundary.
- Prevents malformed URLs from being accepted as endpoint configuration.

### Decision 23: Partial Updates

Choice: Use HTTP PATCH for endpoint updates.

Reason:
- Allows clients to modify selected endpoint fields without resending the entire resource.
- Uses Pydantic `model_dump(exclude_unset=True, exclude_none=True)` to avoid unintended null assignments.

### Decision 24: Tenant Isolation

Choice: Include the authenticated tenant ID in endpoint lookup queries.

Reason:
- Prevents one tenant from reading, modifying, or deleting another tenant's endpoints.
- Returns 404 for inaccessible endpoint IDs rather than revealing another tenant's resource existence.

### Decision 25: Endpoint Deletion

Choice: Current implementation uses hard deletion as an initial CRUD operation.

Reason:
- Demonstrates endpoint deletion functionality.

Follow-up:
- Evaluate soft deletion or deactivation before production because cascading deletion can erase delivery history.

### Day 4 Follow-up Risks
- Endpoint creation currently uses a temporary secret placeholder. Secure secret generation and encryption remain pending.
- URL validation alone is not sufficient SSRF protection. DNS resolution and IP validation will be implemented later.
- Audit logging for endpoint operations remains to be integrated.

## Day 5 — Event Ingestion and Idempotency

### Decision 26: Tenant-Scoped Idempotency

**Choice:** Enforce uniqueness on `(tenant_id, idempotency_key)`.

**Reason:**
- Prevents duplicate event creation for the same tenant and key.
- Allows different tenants to independently use the same idempotency key.
- Uses a database unique constraint as the final consistency guard.

### Decision 27: Duplicate Request Handling

**Choice:** Return the original event response when the same idempotency key is reused with identical event data.

**Reason:**
- Client retries should not create duplicate events or deliveries.
- Reusing a key with different event data returns HTTP 409 Conflict.

### Decision 28: Transactional Outbox

**Choice:** Persist the event, its delivery records, and corresponding outbox records in one PostgreSQL transaction.

**Reason:**
- Prevents event and delivery records from being committed without their corresponding outbox records.
- Allows a separate relay to publish pending outbox records to Redis in a later stage.

### Decision 29: Request Payload Size Limit

**Choice:** Limit POST `/v1/events` request bodies to 1 MB using ASGI middleware.

**Reason:**
- Prevents excessively large event requests from consuming unnecessary application resources.
- Enforces the limit against the actual received body size.

### Decision 30: Separate Automated Test Database

**Choice:** Use a dedicated PostgreSQL test database configured through `TEST_DATABASE_URL`.

**Reason:**
- Keeps automated tests isolated from the development database.
- Uses transaction rollback to clean up data between tests.

### Day 5 Follow-up Risks
- Concurrent idempotency conflicts are handled through the database unique constraint and an `IntegrityError` recovery path; true concurrent-request behavior still needs dedicated testing.
- The manual payload-size testing script is kept separate from pytest test discovery.
- The outbox relay and Redis delivery worker are not implemented yet.
- The request-size middleware buffers the request body in memory; production deployment should also consider upstream proxy limits and resource controls.