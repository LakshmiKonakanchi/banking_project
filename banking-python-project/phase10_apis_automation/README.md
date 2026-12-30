# Phase 10 — APIs & Automation

## Concept
Exposing your work as a service (FastAPI) and consuming external services
(requests/httpx), plus automating recurring jobs (scheduling) — the glue that turns a
notebook project into something operational.

## Banking use case
1. Build a small **FastAPI mock core-banking API** (`mock_bank_api.py`) exposing
   endpoints like `GET /customers/{id}`, `GET /accounts/{id}/balance`,
   `POST /fraud-check` — this simulates the kind of internal API a real bank team
   would integrate with.
2. Build a **model-scoring API** that wraps the Phase 9 fraud/churn models behind
   `POST /score/fraud` and `POST /score/churn` endpoints.
3. Automate a daily job (APScheduler) that pulls new transactions, scores them for
   fraud, and writes flagged ones to a `fraud_alerts` table.

## Python implementation
See `solution/`:
- `mock_bank_api.py` — FastAPI app with pydantic request/response models, a couple of
  endpoints backed by the Postgres tables
- `scoring_api.py` — FastAPI app loading the Phase-9 `joblib` pipeline at startup,
  exposing a scoring endpoint with pydantic input validation
- `client.py` — a `requests`/`httpx` client wrapper for calling both APIs, with
  timeout + retry (reusing Phase 3's decorator)
- `scheduled_job.py` — APScheduler job: extract new transactions → call scoring API →
  write alerts, runnable as `python -m phase10_apis_automation.scheduled_job`

## Exercises
1. Build `GET /customers/{customer_id}` in FastAPI returning a pydantic response model,
   with a proper 404 when the customer doesn't exist.
2. Build `POST /score/fraud` accepting a transaction payload and returning
   `{"fraud_probability": float, "flagged": bool}`.
3. Write a `requests`-based client function `check_fraud(transaction: dict) -> dict`
   with a 5s timeout and 2 retries on `ConnectionError`/`Timeout`.
4. Schedule the fraud-scoring job to run every 15 minutes with APScheduler; log each
   run's start/end time and row counts processed.
5. Add basic API key auth (a header check) to the scoring API — a minimal but real
   security practice.

## Challenges (senior-level stretch)
- Rewrite the client to use `httpx.AsyncClient` and score a batch of 1,000 transactions
  concurrently instead of sequentially; benchmark the speedup (ties into Phase 11).
- Add request/response logging middleware to the FastAPI app (correlation ID per
  request) so you can trace a single scoring request end-to-end in the logs.
- Containerize the scoring API with a `Dockerfile` (formalized fully in Phase 14) and
  run it alongside Postgres via `docker-compose`.

## Testing
`pytest phase10_apis_automation -v` — uses FastAPI's `TestClient` to test endpoints
without a running server; mocks the scheduled job's dependencies to test it end-to-end
in isolation; asserts retry logic triggers correctly on a simulated timeout.

## Senior-level interview questions
1. **Why use pydantic models for FastAPI request/response instead of raw dicts?**
   — automatic validation, clear API contracts/docs (OpenAPI schema generated for
   free), and type safety catching mismatches before they hit business logic.
2. **How do you version an API that internal teams depend on?** — URL versioning
   (`/v1/`, `/v2/`) or header-based versioning; never silently break a contract that
   other teams' code depends on — deprecate with notice.
3. **What's the difference between `requests` and `httpx`, and when would you pick
   one?** — `httpx` supports async and HTTP/2; pick it for async workloads or when
   already in an async codebase; `requests` remains fine and simpler for sync-only code.
4. **How do you make a scheduled job safe to run twice if it overlaps (e.g. long-running
   run + scheduler fires again)?** — a lock (DB row-lock/advisory lock, or a
   `running` flag with a timestamp) so a second invocation detects an in-progress run
   and skips or waits, rather than double-processing.
5. **How would you secure an internal scoring API that only other backend services
   should call?** — API keys/shared secrets or mTLS/service-mesh auth for internal
   traffic (not user-facing OAuth), plus network-level restriction (internal-only
   ingress) as defense in depth.
