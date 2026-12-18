# Dementia Tracker V1 - Architectural Decisions & Trade-offs

This document outlines the core architectural patterns, technical decisions, and resulting trade-offs within the Dementia Tracker V1 FastAPI application. It is intended to serve as a high-level guide for engineers and interviewers evaluating the system's design.

## 1. System Architecture: Layered vs. Vertical Slicing

**Decision:** The application utilizes a strict **Layered Architecture** (N-Tier) rather than Vertical Slicing. The codebase is divided horizontally into:

- `app/api/routers` (Transport Layer)
- `app/services` (Business Logic Layer)
- `app/db/crud` (Data Access Layer)
- `app/db/models` & `app/schemas` (Domain / DTOs)

**Trade-offs:**

- *Pros:* High separation of concerns. Replacing FastAPI with a different transport layer (e.g., gRPC or a CLI tool) would only require rewriting the `routers` directory.
- *Cons:* To add a single new feature (e.g., "Notes"), developers must touch 4-5 different files across multiple directories, increasing cognitive load compared to a "Vertical Slice" where all Note-related logic lives in one folder.

## 2. Asynchronous Database Selection (`asyncpg` & SQLAlchemy 2.0)

**Decision:** The system employs asynchronous database drivers (`asyncpg`) and SQLAlchemy 2.0's async extensions rather than traditional synchronous drivers (like `psycopg2` blocking calls).

**Trade-offs:**

- *Pros:* Massive scalability for I/O bound workloads. FastAPI can handle thousands of concurrent requests on a single thread while waiting for PostgreSQL to return data.
- *Cons:* Increased complexity in state management. Developers must be extremely careful with lazy-loading relationships in SQLAlchemy, as lazy-loading requires blocking I/O which will crash an async event loop (requiring explicit `joinedload` or async session handling).

## 3. Data Models & Boundary Control

**Decision:** Strict separation between SQLAlchemy ORM Models (Database representation) and Pydantic Schemas (API Data Transfer Objects).

**Trade-offs:**

- *Pros:* Security and boundary control. It prevents "Mass Assignment" vulnerabilities where a user could send an `is_admin=True` JSON payload that accidentally maps directly to the database. It also ensures passwords are never accidentally leaked in API responses.
- *Cons:* High boilerplate. A single domain entity (like `User`) requires writing its fields multiple times (once in SQLAlchemy, once in `UserCreate`, once in `UserRead`), violating the DRY (Don't Repeat Yourself) principle in favor of explicit safety.

## 4. Identity Validation Layer (JWT & Dependency Injection)

**Decision:** Authentication is handled statelessly via JWT (JSON Web Tokens) and injected into routes using FastAPI's `Depends(get_current_user)`.

**Trade-offs:**

- *Pros:* Zero database round-trips to verify sessions. The API can scale horizontally without needing a centralized Redis session store. FastAPI's Dependency Injection makes securing routes a one-liner.
- *Cons:* Because JWTs are stateless, they cannot be easily revoked before they expire. If a user's account is compromised, the token remains valid until its expiration time unless a complex blocklist architecture is implemented.

## 5. Polymorphic Associations (e.g., The Reminder Mnemonic)

**Decision:** Entities like `Reminder` use generic mapping fields (`related_entity_type`, `related_entity_id`) to associate with multiple different tables (Habits, Medications, Notes) rather than strict Foreign Keys.

**Trade-offs:**

- *Pros:* Extreme flexibility. The system can introduce a new feature (e.g., "Appointments") tomorrow, and the Reminder system can link to it immediately without altering the `reminders` database schema.
- *Cons:* Loss of relational database guarantees. Because there is no strict Foreign Key constraint on `related_entity_id`, the database will not prevent orphaned records, nor can it utilize cascade deletions automatically. Referential integrity must be handled manually in the application layer.

## 6. Testing Strategy

**Decision:** Integration tests run against a real PostgreSQL database, created fresh and migrated with Alembic once per test session.

**Trade-offs:**

- *Pros:* Tests exercise real constraints, real enums and real migrations — the same schema production runs.
- *Cons:* API tests share one database for the whole session and avoid collisions by using unique identifiers. Only CRUD tests run inside a rolled-back transaction. Moving every test to per-test transactions is the planned improvement.

## 7. LLM Integration: Provider Behind an Interface

**Decision:** The monthly summary talks to the LLM through a `SummaryClient` Protocol, with a `FakeSummaryClient` for tests and a `RealSummaryClient` for Anthropic's Claude API. The real client translates provider errors (`anthropic.APIError`) into the app's own `SummaryUnavailable` exception. On failure, the endpoint still returns the source records with `"summary": null` and a `summary_error` note, and logs the full error chain. Only clinical content and the month are sent to the LLM; names and internal ids are not.

**Trade-offs:**

- *Pros:* Swapping providers (e.g. a self-hosted medical model) means writing one new class; the router never imports a provider. Tests never call the paid API. A provider outage degrades the feature instead of hiding the patient's records behind a 500.
- *Cons:* Grounding relies on the system prompt, which reduces but cannot guarantee invented content; the source data is returned alongside so the doctor can verify. Free-text notes may still contain names a caregiver typed.

## 8. On-Demand Summary vs. Scheduled Job

**Decision:** The summary is generated synchronously inside the request (6 s timeout, 1 retry), not by a scheduled monthly job that emails the doctor.

**Trade-offs:**

- *Pros:* No scheduler, no email provider, no extra place where health data is stored. A scheduler inside the web app would run once per instance (duplicate emails) and would not fire if the platform scales to zero.
- *Cons:* The caregiver waits for the LLM, up to about 12 s in the worst case. Doctors cannot receive summaries automatically; that needs doctor access rules first and is planned for v2.
