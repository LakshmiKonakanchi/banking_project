# Phase 14 — Production Python

## Concept
The practices that make code deployable and maintainable by a team: packaging
(`pyproject.toml`), structured logging, centralized config (already started in
`config/settings.py`), Docker, and CI/CD basics — turning "it works on my machine"
into "it works in the pipeline."

## Banking use case
Package the whole project as an installable Python package, containerize the scoring
API and scheduled job (Phase 10/11), and set up a GitHub Actions pipeline that lints,
type-checks, and tests every push — the same bar a real bank engineering team would
hold a data platform repo to.

## Python implementation
See `solution/` and repo root:
- `pyproject.toml` — project metadata, dependencies, `ruff`/`mypy`/`pytest` config in
  one place (replacing scattered `setup.py`/`setup.cfg`/`pytest.ini`)
- `config/logging_config.py` (already present) — extended with structured
  (JSON) logging for production, human-readable for local dev, controlled by
  `ENVIRONMENT`
- `Dockerfile` — multi-stage build for the scoring API (Phase 10), slim final image
- `docker-compose.yml` — Postgres + scoring API + scheduled job, one command to run
  the whole stack locally
- `.github/workflows/ci.yml` — GitHub Actions: `ruff check`, `mypy`, `pytest --cov`,
  fails the build on any failure

## Exercises
1. Write `pyproject.toml` for this project (build system, dependencies, `[tool.ruff]`,
   `[tool.mypy]`, `[tool.pytest.ini_options]` sections).
2. Extend `logging_config.py` to emit JSON logs when `ENVIRONMENT=production` and
   human-readable colored logs (via `rich`) when `ENVIRONMENT=development`.
3. Write a multi-stage `Dockerfile` for the Phase-10 scoring API (build stage installs
   deps, final stage copies only what's needed — minimize image size).
4. Write `docker-compose.yml` bringing up Postgres + the scoring API together, with the
   API waiting for Postgres to be healthy before starting.
5. Write `.github/workflows/ci.yml` running lint + type-check + tests on every push
   and pull request, using a Postgres service container for integration tests.

## Challenges (senior-level stretch)
- Add a pre-commit config (`.pre-commit-config.yaml`) running `ruff`/`black` locally
  before every commit, so CI failures become rare rather than the first line of defense.
- Add a semantic-versioning release step to CI (tag-triggered) that builds and pushes a
  Docker image tagged with the version.
- Write a `docs/architecture.md` documenting the whole pipeline (data flow diagram in
  words/ASCII) as you would for onboarding a new senior engineer to the team.

## Testing
CI itself is the test here: a clean clone of the repo, running
`pip install -e .[dev] && ruff check . && mypy . && pytest --cov` should pass with zero
manual setup beyond `docker-compose up -d postgres`.

## Senior-level interview questions
1. **Why put all tool config in `pyproject.toml` instead of separate config files?** —
   one canonical source of truth for project metadata and tool config, less clutter,
   and it's the modern Python packaging standard (PEP 518/621).
2. **What's the point of a multi-stage Dockerfile?** — keeps the final runtime image
   small and secure by excluding build-only dependencies/compilers, reducing attack
   surface and image pull time.
3. **Why JSON-structured logs in production instead of plain text?** — machine-parseable
   by log aggregators (e.g. ELK/CloudWatch), enabling querying/alerting on fields like
   `customer_id` or `error_type` rather than grepping text.
4. **What should a CI pipeline block on, and what's better left as a warning?** — block
   on test failures, type errors on changed code, and lint errors on new/changed code;
   things like coverage percentage drops or complexity warnings can be softer gates
   depending on team maturity.
5. **How do you handle secrets (DB passwords, API keys) safely across local dev, CI, and
   production?** — never commit them; `.env` (gitignored) locally, CI secrets store
   (e.g. GitHub Actions secrets) in CI, and a secrets manager (Vault/cloud KMS) in
   production — never the same secret reused carelessly across environments either.
