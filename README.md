# GSE Pulse

Ghana Stock Exchange prices, analytics and a daily AI market brief.

## Layout

```
db/migrations/        numbered .sql files, applied in order, once each
src/gse_pulse/        the Python package (config, migrate; ingestion and API come next)
tests/                pytest; schema tests run against a real PostgreSQL
.github/workflows/    CI: lint, apply migrations, run tests on every push and PR
```

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env          # then set DATABASE_URL
export $(cat .env | xargs)
python -m gse_pulse.migrate
pytest -q
```

Warning: the tests drop and recreate the `public` schema, so point
`DATABASE_URL` at a test database, never one with data you want to keep.
