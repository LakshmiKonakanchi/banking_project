# Phase 8 — Feature Engineering

## Concept
Turning raw transactional/behavioural history into model-ready features: RFM
(Recency/Frequency/Monetary), rolling behavioural aggregates, categorical encoding, and
— critically — **avoiding data leakage** (using future information a model wouldn't
have at prediction time).

## Banking use case
Build the feature table that Phase 9's models (churn, fraud, default, segmentation)
will consume: per-customer RFM features, transaction velocity (txns per day/week),
average transaction amount trend, digital-engagement features (login frequency), and
loan/credit features (utilization ratio, days-past-due history) — each computed
**as of a specific cutoff date** to prevent leakage.

## Python implementation
See `solution/`:
- `rfm.py` — Recency (days since last txn), Frequency (txn count in window), Monetary
  (total spend in window), computed per customer as-of a cutoff date
- `behavioral_features.py` — transaction velocity, spend trend (slope of last 6 months),
  channel-mix ratios (e.g. % transactions via mobile vs branch)
- `credit_features.py` — credit utilization (`balance / credit_limit`), payment
  regularity, days-past-due trend
- `encode.py` — one-hot / target / ordinal encoding for categoricals (`province`,
  `employment_status`), with train/test-safe fitting (fit on train only)
- `feature_pipeline.py` — assembles the final feature table with an explicit
  `as_of_date` parameter threaded through every function

## Exercises
1. Implement RFM features parameterized by `as_of_date`, so re-running for a past date
   never sees transactions after that date (this is the leakage test).
2. Implement `credit_utilization_ratio` and bucket it into risk tiers.
3. Implement a target-encoded `province_default_rate` feature — fit encoding on a
   training split only, then explain why fitting on the full dataset would leak.
4. Build a feature table join across accounts/transactions/loans/credit_cards keyed by
   `customer_id`, one row per customer, ready for modeling.
5. Write an automated check: assert no feature column correlates perfectly (>0.99) with
   the label — a common leakage smell test.

## Challenges (senior-level stretch)
- Implement a proper time-based train/validation split (e.g. train on data as-of
  month M, validate on M+1) instead of random splitting — explain why random splitting
  is wrong for this kind of temporal behavioural data.
- Build a small feature store pattern: a versioned Parquet/Postgres table of features
  keyed by `(customer_id, as_of_date)` so features are computed once and reused across
  models (churn, fraud, default) instead of recomputed per notebook.
- Add SHAP-free feature importance sanity checks (e.g. simple univariate AUC per
  feature) before full model training in Phase 9, to catch leaky features early.

## Testing
`pytest phase08_feature_engineering -v` — a dedicated `test_no_leakage.py` asserts RFM
and behavioral features computed as-of date D never use transactions after D (built
using a fixture with transactions both before and after the cutoff).

## Senior-level interview questions
1. **What is data leakage, and give a banking-specific example.** — using information
   unavailable at prediction time; e.g. using `days_past_due` computed *after* the
   default event to predict that same default, or target-encoding on the full dataset
   before splitting.
2. **Why is random train/test splitting often wrong for behavioural/time-series-like
   data?** — it lets future information leak into training via nearby-in-time rows and
   overstates real-world performance; use time-based splits instead.
3. **How do you engineer features for a customer with very little transaction
   history?** — explicit "cold start" handling: use fewer-history-required aggregates,
   impute conservatively, or add a `tenure_days`/`n_observations` feature so the model
   can learn to trust these features less for new customers.
4. **What's the difference between one-hot, ordinal, and target encoding, and when do
   you use each?** — one-hot for low-cardinality nominal categories; ordinal when there's
   a genuine order; target encoding for high-cardinality categoricals, fit strictly on
   training data (often with smoothing/cross-fold encoding) to avoid leakage.
5. **How would you productionize a feature pipeline so training and serving use
   identical logic?** — a shared feature-computation module/library (not duplicated
   notebook code) called by both the training pipeline and the real-time/batch scoring
   pipeline — the core idea behind a feature store.
