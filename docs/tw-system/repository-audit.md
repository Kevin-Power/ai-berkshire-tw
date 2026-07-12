# Repository audit

Baseline: upstream `459c0c244b1c4030a6d2616176fd2e0ca198ac4d`, audited 2026-07-13.

## What exists

- Nineteen canonical Claude workflows in `skills/` and generated Codex counterparts.
- Standalone financial calculation, screening, audit, and data scripts in `tools/`.
- Synchronization scripts for Claude and Codex entrypoints.
- A large body of research outputs that must remain untouched.

## Reusable components

- `tools/financial_rigor.py` for exact financial calculations.
- `tools/report_audit.py` for publication checks.
- The `skills/` to `codex-skills/` generation pipeline.
- Existing value-investing workflows and report conventions.

## Gaps addressed by the Taiwan platform

- No installable Python package, typed domain model, database, web API, or dashboard.
- No automated test suite, dependency manifest, type checking, or lint configuration.
- Existing market scripts are source-specific and do not share provider contracts.
- Research artifacts do not use a common evidence identifier or run manifest.
- No deployment blueprint or health/readiness contract.

## Compatibility risks

- Existing tools are executable scripts; changing their imports could break user workflows.
- Existing generated skills must not be edited directly.
- Several upstream text files have mixed encodings. New files use UTF-8 without rewriting them.
- Render has an ephemeral filesystem, so deployment persistence must use PostgreSQL.

## Scope decision

The new code lives under `src/guwenguanzhi/`. Existing tools and reports remain compatible.
Initial delivery is read-only and cannot place orders.
