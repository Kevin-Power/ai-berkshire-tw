# Taiwan research platform architecture

```text
TWSE / TPEx / demo providers
          |
          v
 canonical quote models ----> deterministic Evidence IDs
          |                              |
          v                              v
   research services ------------> run repository
          |
     +----+----+
     |         |
     v         v
 FastAPI     CLI / Cron
     |
 Dashboard + JSON API
```

The domain layer owns financial types and rules. Providers translate external schemas into
canonical models. Services create evidence-backed outputs. API, CLI, and scheduled jobs are
thin delivery layers over the same services.

Local development defaults to deterministic demo data and SQLite. Render uses PostgreSQL via
`DATABASE_URL`. Public data access is opt-in through `GWI_DATA_PROVIDER`.

Every research output carries an `as_of`, provider, schema version, run ID, Evidence IDs, and a
research-only disclaimer. Trading is rejected in configuration rather than merely hidden in UI.
