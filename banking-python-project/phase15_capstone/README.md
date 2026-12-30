# Phase 15 — Senior AI Data Engineering Capstone

## Concept
Integrate everything (Phases 1–14) into one coherent, end-to-end system — the kind of
project you'd actually put on a portfolio/CV and walk an interviewer through for 30
minutes without gaps.

## Banking use case: "Real-Time Fraud & Risk Intelligence Platform"
A single pipeline + API + dashboard system that:
1. **Ingests** new raw transaction/customer extracts (Phase 2/5) into staging Postgres
2. **Cleans & validates** them (Phase 6), quarantining bad records with reasons
3. **Engineers features** as-of the current run date, leakage-checked (Phase 8)
4. **Scores** every new transaction for fraud and every customer for churn/default risk,
   via the FastAPI scoring service (Phase 10), processed concurrently (Phase 11)
5. **Persists** results to `analytics.*` tables (Phase 5) with full audit/logging
6. **Serves** an operations dashboard (Phase 13) showing fraud alerts, risk analytics,
   and a customer 360 view
7. Is **tested** (Phase 12), **packaged, containerized, and CI-tested** (Phase 14)

## Deliverables checklist
- [ ] `pipeline/run_pipeline.py` — single entrypoint orchestrating ingest → clean →
      feature → score → persist, with structured logging and an audit table of run
      metadata (rows in/valid/rejected/scored, duration, errors)
- [ ] `pipeline/config.yaml` — run configuration (as_of_date, batch size, thresholds)
      loaded via the Phase-14 settings pattern, not hardcoded
- [ ] Fraud, churn, and default models trained, versioned (`joblib` + metadata JSON),
      and served via the scoring API
- [ ] Dashboard(s) from Phase 13 pointed at the real pipeline output
- [ ] `docker-compose.yml` bringing up Postgres + scoring API + dashboard together
- [ ] `.github/workflows/ci.yml` green on a clean clone
- [ ] `docs/architecture.md` — a diagram (ASCII or Mermaid) + written walkthrough of
      the whole system, written as if onboarding a new senior teammate
- [ ] `README.md` (this repo's root one, extended) with setup instructions a stranger
      could follow end-to-end in under 15 minutes

## Suggested build order (2–4 weeks part-time)
1. Wire the orchestrator skeleton first with stub steps that just log (prove the shape
   before filling in logic) — a senior habit: get the integration seam right early.
2. Fill in ingest → clean → feature steps, reusing Phase 5/6/8 modules directly
   (don't rewrite — this is the payoff of building them properly earlier).
3. Wire in real scoring calls to the Phase 10 API (start synchronous, then add the
   Phase 11 async/concurrent version behind a flag, benchmark both).
4. Point the Phase 13 dashboards at the pipeline's actual output tables.
5. Add tests last-mile: an end-to-end pipeline test on a small fixture dataset that
   asserts the whole thing runs and produces expected row counts/no crash.
6. Containerize, wire CI, write the architecture doc.

## Testing
`pytest phase15_capstone -v` — one true end-to-end integration test: seed a small
known dataset, run the full pipeline, assert staging/analytics/alert row counts and
that at least one known "obviously fraudulent" planted transaction gets flagged.

## Senior-level interview questions (capstone-level)
1. **Walk me through this project end-to-end.** — practice a crisp 2-minute narrative:
   problem → data → pipeline stages → models → serving → monitoring, without getting
   lost in any one phase's details unless asked to go deeper.
2. **Where's the single point of failure in this design, and how would you mitigate
   it?** — likely the scoring API or Postgres; discuss retries/circuit breakers,
   read replicas, and what "degraded mode" looks like if the model service is down
   (e.g. queue transactions for later scoring rather than dropping them).
3. **How would this change if data volume grew 100x?** — discuss moving heavy
   aggregation into Postgres/Polars streaming rather than pandas-in-memory, batching
   API scoring calls, and where you'd introduce partitioning or a real message queue.
4. **How do you know the models are still accurate six months after deployment?** —
   monitoring plan: feature/prediction drift (Phase 9), delayed ground-truth
   reconciliation for default models, scheduled retraining cadence, and alerting
   thresholds — not "assume it still works."
5. **What would you cut first if you had half the time to build this?** — a good
   answer prioritizes correctness/data quality (Phases 5/6) and a minimal working
   pipeline over dashboards/polish — shows judgment about what actually matters in a
   banking context (trustworthy numbers over pretty charts).
