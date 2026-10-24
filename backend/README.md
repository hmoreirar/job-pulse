# JobPulse Backend

REST API for the JobPulse platform. Built with Python and FastAPI.

## Getting Started

```bash
uv venv
source .venv/bin/activate
uv sync
uv run uvicorn app.main:create_app --factory --reload
```

Open http://localhost:8000/docs for interactive documentation.

## Configuration

Environment variables (or `backend/.env`):

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | required | PostgreSQL connection string |
| `API_KEYS` | `""` | Comma-separated keys for write operations. Mutations return 401 when empty. |
| `CORS_ORIGINS` | `""` | Comma-separated allowed origins. No CORS headers when empty. |
| `DEBUG` | `false` | Debug mode |
| `ENVIRONMENT` | `development` | Environment name |

Read endpoints are public. `POST`, `PATCH` and `DELETE` on `/api/v1/jobs` and
`/api/v1/companies` require the `X-API-Key` header:

```bash
curl -X POST http://localhost:8000/api/v1/companies \
  -H "X-API-Key: $API_KEYS" \
  -H "Content-Type: application/json" \
  -d '{"name": "Acme"}'
```

Duplicate writes return `409 Conflict`: company names are unique, and jobs are
deduplicated per source via `dedup_key` (derived from `external_id`,
`source_url`, or title + company + `posted_at`).

## Stats

`GET /api/v1/stats` (public) returns aggregated market data: totals, jobs by
source/experience/employment type, salary min/avg/max (avg = mean midpoint),
top companies and jobs posted in the last 30 days.

## Scraper

One-shot run (seeds the database with the full GetOnBoard feed):

```bash
uv run python -m app.scrapers.getonboard
```

Daemon mode (used by the `scraper` compose service):

```bash
uv run python -m app.scrapers.getonboard --loop --interval 3600
```

Each run upserts every job in the feed and then deactivates (`is_active=false`)
the jobs of that source that were not seen in the batch. Jobs that reappear are
reactivated automatically. An empty batch never deactivates anything.

The GetOnBoard API requires a country filter, so the scraper iterates the
`COUNTRIES` list (CL, AR, CO, MX, PE, UY, ES by default). Override with:

```bash
GETONBOARD_COUNTRIES=CL,AR uv run python -m app.scrapers.getonboard
```

## Tests

```bash
uv run pytest -v
```
