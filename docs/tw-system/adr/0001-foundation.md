# ADR 0001: Evidence-first Render foundation

Status: accepted, 2026-07-13.

## Decision

- Use a Python 3.11+ FastAPI application with a server-rendered dashboard.
- Use Pydantic immutable domain models and `Decimal` for market values.
- Use provider protocols so demo, TWSE, TPEx, and later FinMind/Shioaji share contracts.
- Use deterministic evidence hashes and persist complete research envelopes.
- Use SQLAlchemy with SQLite locally and PostgreSQL on Render.
- Keep trading disabled as a validated invariant.

## Why

A single web service is inexpensive and straightforward to operate on Render. The evidence model
prevents UI and agent prose from becoming the source of truth. PostgreSQL avoids data loss on
Render's ephemeral filesystem while SQLite keeps local development friction low.

## Consequences

The first release favors auditable research over real-time throughput. Intraday streaming and
LLM orchestration must fit the same contracts later. Schema migrations will be introduced before
the first production-breaking database change.
