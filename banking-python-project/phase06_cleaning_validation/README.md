# Phase 6 — Data Cleaning & Validation

## Concept
Turning the deliberately dirty raw data into trustworthy analytics tables: schema
validation (pydantic), deduplication strategies, missing-value handling, outlier
detection, and a taste of an industry data-quality tool (Great Expectations).

## Banking use case
The raw `customers`, `accounts`, and `transactions` extracts contain: duplicate
customer rows, invalid emails, negative account balances that shouldn't be negative,
transaction amount outliers, and orphaned `account_id`s in transactions. Build a
cleaning module that quarantines bad records (with reasons) rather than silently
dropping or "fixing" them.

## Python implementation
See `solution/`:
- `schemas.py` — pydantic models (`CustomerRecord`, `AccountRecord`, `TransactionRecord`)
  with validators (email format, DOB not in the future, non-negative balances where
  applicable)
- `dedup.py` — exact-duplicate removal, and fuzzy near-duplicate detection on
  `(first_name, last_name, dob)` using simple normalization (not ML matching yet)
- `outliers.py` — IQR and z-score based outlier flags on transaction amounts
- `quarantine.py` — a `clean_dataset(df, schema) -> (valid_df, rejected_df)` pattern
  used everywhere, with rejection reasons preserved
- `ge_checkpoint.py` — a small Great Expectations suite as an "industry tool" cameo

## Exercises
1. Define pydantic models for all three entities with field validators; run every raw
   row through them and split into `valid`/`rejected` with a `reason` column.
2. Implement `find_duplicate_customers(df)` two ways: exact-row dedup and
   name+DOB fuzzy match; discuss false-positive risk of the fuzzy approach.
3. Implement IQR-based outlier flagging on `transactions.amount`; visualize before/after.
4. Handle missing `annual_income` three ways: drop, mean/median impute, model-based
   impute (flag for Phase 8/9) — implement the first two now.
5. Produce a data-quality report (row counts in/valid/rejected per rule) as a small
   DataFrame or printed table.

## Challenges (senior-level stretch)
- Design a reusable `Validator` protocol/interface so new entity types can plug into
  the same `clean_dataset()` function without changing its code (open-closed principle).
- Implement a "quarantine table" pattern in Postgres (`staging.rejected_records`) that
  stores the raw row (as JSONB) + rejection reason, so nothing is ever silently lost.
- Add a Great Expectations checkpoint that fails the pipeline (non-zero exit) if
  data quality drops below a threshold (e.g. >2% rejected rows) — wire into Phase 14 CI.

## Testing
`pytest phase06_cleaning_validation -v` — table-driven tests (one test per validation
rule with a valid and invalid example), dedup tests with known planted duplicates,
outlier tests with known planted extreme values.

## Senior-level interview questions
1. **Would you ever silently drop invalid rows in a banking pipeline? Why/why not?**
   — No — regulatory and audit requirements mean every rejected record must be
   traceable; quarantine with a reason, never silent deletion.
2. **How do you decide between mean/median imputation and a model-based imputation?**
   — mean/median is fast and fine for MCAR (missing completely at random) data with low
   missingness; model-based (e.g. regression/KNN imputer) is worth it when missingness
   correlates with other features and the imputed value feeds a downstream model.
3. **IQR vs z-score for outlier detection — when does each fail?** — z-score assumes
   roughly normal data and is itself skewed by extreme outliers (not robust); IQR
   (median-based) is more robust to skewed/heavy-tailed distributions like transaction
   amounts.
4. **How would you validate data at scale (millions of rows) without it becoming the
   bottleneck?** — vectorised validation (pandas/NumPy boolean masks) instead of
   per-row Python validation where possible; reserve pydantic per-row validation for
   smaller batches or use it to generate the vectorised rules.
5. **What's the danger of "cleaning" data by just fixing it in place (e.g. clipping
   outliers) without flagging it?** — you silently alter ground truth; anyone auditing
   or debugging downstream numbers loses the ability to trace back to what actually
   happened, and genuine fraud/errors might get masked as "cleaned."
