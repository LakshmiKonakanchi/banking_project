# Phase 4 — pandas / NumPy / Polars

## Concept
Vectorised data manipulation is the daily bread of data engineering/analytics roles.
This phase covers pandas (the industry default), NumPy (the array engine underneath),
and Polars (the modern, faster, lazy-evaluation alternative) side-by-side, on the same
banking tasks, so you can compare APIs and performance directly.

## Banking use case
Given the full `transactions` table (millions of rows once scaled up) and `accounts`,
`customers` tables: compute per-customer monthly spend, rolling 3-month averages,
top merchant categories, account-balance trend, and a "high-value customer" flag —
once in pandas, once in Polars, and profile both.

## Python implementation
See `solution/`:
- `pandas_transforms.py` — `groupby().agg()`, `pivot_table`, `merge`, rolling windows
  (`.rolling(3).mean()`), vectorised NumPy ops (`np.where`, `np.select`) for flags
- `polars_transforms.py` — the same logic in Polars' expression API (`pl.col(...)`),
  lazy frames (`pl.scan_parquet`), and `group_by().agg()`
- `benchmark.py` — times both on the same dataset at increasing sizes, plots results

## Exercises
1. Compute total and average transaction amount per customer per month (pandas
   `groupby(["customer_id", pd.Grouper(freq="M")])`).
2. Compute a 3-month rolling average of monthly spend per customer.
3. Use `np.select` to bucket customers into risk tiers from multiple conditions at once
   (avoid chained `.apply()` with Python loops — explain why it's slow).
4. Reproduce exercises 1–3 in Polars using lazy evaluation (`.lazy()...collect()`).
5. Merge `transactions` with `accounts` and `customers` to build one denormalized
   "analytics table"; compare `pd.merge` vs Polars `join` performance at 1M+ rows.

## Challenges (senior-level stretch)
- Rewrite a chained-`.apply(lambda...)` pipeline to be fully vectorised; benchmark
  before/after (`%timeit` or `time.perf_counter`).
- Process a dataset larger than RAM using Polars' streaming/lazy engine
  (`pl.scan_csv(...).filter(...).collect(streaming=True)`).
- Implement the same aggregation in pure NumPy arrays (no pandas/Polars) for a subset
  of columns — understand what pandas/Polars save you from writing by hand.

## Testing
`pytest phase04_pandas_numpy_polars -v` — asserts pandas and Polars results agree
(within float tolerance) on identical aggregations; regression-tests rolling-window edge
cases (first 2 months with insufficient history).

## Senior-level interview questions
1. **Why is `.apply(lambda row: ...)` often an anti-pattern in pandas?** — it falls back
   to row-by-row Python execution, losing vectorisation; prefer vectorised ops,
   `np.where`/`np.select`, or `.map()` on a Series for elementwise dict lookups.
2. **What's the difference between Polars' eager and lazy API, and why does it matter
   at scale?** — lazy builds a query plan first (`.lazy()`), letting the optimizer
   push down filters/projections before execution, similar to Spark's Catalyst.
3. **How do you handle a `merge`/`join` that unexpectedly explodes row count?** — check
   cardinality of the join key beforehand (`df[key].duplicated().sum()`), use
   `validate="one_to_many"` in `pd.merge` to fail fast on unexpected duplicates.
4. **When would you reach for Polars over pandas in production?** — larger-than-comfortable
   datasets, need for multi-threaded execution by default, stricter typing, and when
   query-plan optimization (lazy) gives meaningful speedups.
5. **How does NumPy achieve its speed over pure Python loops?** — contiguous typed
   memory buffers (no per-element Python object overhead) and vectorised C-level loops
   (SIMD), avoiding the interpreter loop entirely.
