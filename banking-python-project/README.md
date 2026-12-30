# Senior Banking Data Engineering & AI — Python Mastery Project

A single, realistic, progressively-structured project for becoming senior-level strong
in Python for AI Data Engineer / Data Engineer / Analytics Engineer / Data Analyst /
Data Scientist roles.

**Python is the star. PostgreSQL is only a data source/target** — `sql/schema.sql` is the
only substantial SQL you'll write; everything after it is Python talking to Postgres.

## Domain

A synthetic retail bank: customers, accounts, transactions, loans, credit cards, KYC,
fraud cases, branches, products, digital banking sessions, customer activity logs.
`data_generation/generate_data.py` loads **clean, referentially-consistent** data into
Postgres (your "core banking system") and separately writes **deliberately dirty**
CSV/JSON/Parquet extracts to `data/raw/` (missing values, duplicates, invalid enums,
outliers, orphaned FKs, inconsistent encodings) — those raw files are what you ingest
and clean in Phases 5–6, never the clean Postgres tables directly.

## Environment

- Python 3.12, VS Code, Git/GitHub, PostgreSQL 16
- ```bash
  python3.12 -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  cp config/.env.example config/.env   # then edit with your local Postgres creds
  ```

## Setup

```bash
createdb banking_db
psql -d banking_db -f sql/schema.sql
python -m data_generation.generate_data --customers 3000 --seed 42
```

Then work through `phase01_python_fundamentals/` → `phase15_capstone/` in order.
Every phase folder contains a `README.md` with: **Concept, Banking use case, Python
implementation, Exercises, Challenges, Testing, Senior-level interview questions**,
plus a `solution/` reference implementation and `test_*.py`.

## Repo layout

```
banking-python-project/
├── sql/schema.sql                  # the only SQL in the project
├── data_generation/generate_data.py
├── data/raw/ data/processed/       # gitignored, regenerated locally
├── config/settings.py, logging_config.py, .env.example
├── phase01_python_fundamentals/ ... phase15_capstone/
├── requirements.txt
└── README.md
```

## The 15 phases

1. **Python Fundamentals** — correctness habits (Decimal for money, exceptions, comprehensions)
2. **Python for Data** — files, JSON/CSV/Excel/Parquet, stdlib (pathlib, csv, json, re)
3. **Advanced Python** — OOP, decorators, generators, context managers, typing, dataclasses
4. **pandas / NumPy / Polars** — vectorised transforms on transaction/account data
5. **Data Ingestion & ETL** — psycopg, SQLAlchemy, requests/httpx, ELT pipelines
6. **Data Cleaning & Validation** — pydantic, Great Expectations cameo, dedup, outliers
7. **EDA & Analytics** — transaction analysis, cohort/retention, risk analytics
8. **Feature Engineering** — RFM, behavioural aggregates, encoding, leakage awareness
9. **Machine Learning (scikit-learn)** — churn, fraud detection, loan default, segmentation
10. **APIs & Automation** — FastAPI mock core-banking API, requests/httpx, scheduling
11. **Real-Time Python Processing** — async/concurrency, streaming simulation, queues
12. **Testing & Performance** — pytest, hypothesis, profiling, vectorization, benchmarking
13. **Dashboards** — Streamlit + Plotly (fraud/churn/risk dashboards)
14. **Production Python** — packaging, logging, config, Docker, CI/CD (GitHub Actions)
15. **Senior AI Data Engineering Capstone** — end-to-end pipeline + model + API + dashboard

## Git workflow

```bash
git init && git add . && git commit -m "chore: scaffold banking python project"
git checkout -b phase-01
# work, commit small, self-review like a PR
git checkout main && git merge phase-01
```
Branch per phase. Phase 14 adds `.github/workflows/ci.yml` running `pytest` + `ruff`.
