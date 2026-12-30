# Phase 5 — Data Ingestion & ETL (psycopg, SQLAlchemy, requests/httpx)

## Concept
Moving data reliably between systems: raw files → Postgres, Postgres → analytics
tables, and external APIs → your pipeline. Covers direct `psycopg` (fast bulk COPY),
SQLAlchemy (ORM/Core for portability and safety), and HTTP clients for enrichment data
(e.g. FX rates).

## Banking use case
Build an ELT pipeline: ingest the dirty raw files from `data/raw/` (Phase 2) into
staging tables, enrich transactions with a live FX rate via `requests`/`httpx`, then
load a cleaned, denormalized `analytics.customer_transactions` table back into Postgres
— all orchestrated by one Python script with clear stages and logging.

## Python implementation
See `solution/`:
- `extract.py` — reads raw CSV/JSON/Parquet into pandas DataFrames
- `load_staging.py` — bulk-loads into `staging.*` tables using `psycopg.copy` (fast
  path) vs `df.to_sql` via SQLAlchemy (portable path) — both implemented, benchmarked
- `enrich_fx.py` — calls a public FX-rate API with `httpx`, with timeout + retry
  (reuses the `@retry` decorator from Phase 3)
- `transform_load.py` — SQL-light Python transforms, then loads `analytics.*` tables
- `pipeline.py` — orchestrates extract → stage → enrich → transform → load with logging

## Exercises
1. Implement `bulk_copy_to_staging(df, table_name, conn)` using `psycopg`'s COPY
   protocol; compare load time vs `to_sql(method="multi")`.
2. Write `get_fx_rate(base, quote) -> Decimal` with `httpx`, a 3s timeout, and the
   Phase-3 retry decorator; cache results for 1 hour (TTL cache from Phase 3 challenge).
3. Build a SQLAlchemy Core (not ORM) insert statement for `analytics.customer_transactions`
   using `on_conflict_do_update` (upsert) — idempotent re-runs of the pipeline.
4. Add a `--dry-run` CLI flag (argparse) that runs extract/transform but skips the load.
5. Log every stage's row counts (in, out, rejected) to a `pipeline_runs` audit table.

## Challenges (senior-level stretch)
- Make the pipeline idempotent: running it twice on the same day must not duplicate
  rows (use a natural key + upsert, or a `load_date` partition + delete-then-insert).
- Add a circuit-breaker around the FX API call: after 3 consecutive failures, skip
  enrichment for the rest of the run and flag affected rows rather than hanging.
- Compare SQLAlchemy ORM vs Core for this pipeline; justify which you'd pick in
  production and why (Core: more control/performance; ORM: less boilerplate for CRUD).

## Testing
`pytest phase05_ingestion_etl -v` — mocks the FX API (`respx` or `httpx` transport
mock) so tests never hit the network; uses a test Postgres schema/transaction rollback
per test to avoid polluting real data; asserts upsert idempotency explicitly.

## Senior-level interview questions
1. **ETL vs ELT — what changed, and why does it matter for a Python pipeline?** — ELT
   loads raw data first and transforms inside the warehouse/Postgres, leaning on the
   engine's compute; ETL transforms before loading. Python-based ELT often still does
   "light T" in Python for logic not expressible cleanly in SQL.
2. **How do you make a load pipeline idempotent?** — natural keys + upserts, or
   partition-by-date with delete-then-insert, so re-running after a failure doesn't
   duplicate data.
3. **When would you use raw `psycopg` COPY over an ORM for loading?** — bulk loads of
   large volumes where throughput matters; ORMs add per-row overhead that's fine for
   transactional CRUD but wrong for millions-of-rows batch loads.
4. **How do you handle a third-party API that's sometimes slow/down?** — timeouts,
   retries with backoff, and a circuit breaker so one flaky dependency doesn't hang or
   crash the whole pipeline; always have a fallback/skip path.
5. **How do you avoid SQL injection in dynamically-built queries even when not writing
   raw SQL by hand?** — always use parameterized queries/bound parameters (psycopg's
   `%s` placeholders, SQLAlchemy's bound params), never f-string user input into SQL.
