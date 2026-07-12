# Render deployment

The root `render.yaml` defines one FastAPI web service and one PostgreSQL database in Singapore.
Both default to free plans so applying the Blueprint does not intentionally create a paid service.

## Cost and persistence

- The web service and PostgreSQL database use Render free plans for initial validation.
- Free PostgreSQL expires after 30 days and has no backups. Upgrade the database before treating
  stored research history as durable.
- Scheduled collection is not enabled by the default Blueprint because Render Cron Jobs have a
  minimum monthly charge.
- No application state is stored on the web service filesystem.

## Deploy

1. Push this branch to a GitHub repository owned by the operator.
2. In Render, create a Blueprint and select that repository.
3. Review the two free resources before applying.
4. Wait for `/health` to pass and verify `/ready` returns `database=connected`.
5. Generate a market brief from the dashboard and verify it remains available through the latest
   endpoint after a web-service restart.

The free web service initializes its schema in `startCommand` before starting Uvicorn because
Render does not support `preDeployCommand` on the free tier.

## Optional paid schedule

After explicitly approving Render's Cron Job charge, create a Python Cron Job from the same branch:

- Region: Singapore
- Build command: `pip install .`
- Command: `gwi collect-market-brief`
- Schedule: `5 0 * * 1-5`
- Environment: copy `GWI_DATABASE_URL`, set `GWI_ENVIRONMENT=production`,
  `GWI_DATA_PROVIDER=official`, and `GWI_TRADING_ENABLED=false`

Render schedules cron expressions in UTC. `5 0 * * 1-5` is 08:05 Asia/Taipei throughout the year
because Taiwan does not observe daylight saving time. The official provider records the payload
trading date, so weekends and exchange holidays do not get mislabeled as trading days.

## Required safety settings

`GWI_TRADING_ENABLED=false` is mandatory and validated at startup. The platform contains no order
placement code. Provider errors are returned explicitly and never replaced with fabricated data.
