# Render deployment

The root `render.yaml` defines one FastAPI web service, one PostgreSQL database, and one weekday
market-brief cron job in Singapore.

## Cost and persistence

- The web service and PostgreSQL database use Render free plans for initial validation.
- Free PostgreSQL expires after 30 days and has no backups. Upgrade the database before treating
  stored research history as durable.
- The cron service uses Render's Starter plan and therefore incurs a small usage charge with a
  minimum monthly cron charge. Remove the cron service from the Blueprint if scheduled collection
  is not yet wanted.
- No application state is stored on the web service filesystem.

## Deploy

1. Push this branch to a GitHub repository owned by the operator.
2. In Render, create a Blueprint and select that repository.
3. Review the three resources and cost before applying.
4. Wait for `/health` to pass and verify `/ready` returns `database=connected`.
5. Generate a market brief from the dashboard and verify it remains available through the latest
   endpoint after a web-service restart.

Render schedules cron expressions in UTC. `5 0 * * 1-5` is 08:05 Asia/Taipei during the entire
year because Taiwan does not observe daylight saving time. The official provider records the
payload trading date, so weekends and exchange holidays do not get mislabeled as trading days.

## Required safety settings

`GWI_TRADING_ENABLED=false` is mandatory and validated at startup. The platform contains no order
placement code. Provider errors are returned explicitly and never replaced with fabricated data.
