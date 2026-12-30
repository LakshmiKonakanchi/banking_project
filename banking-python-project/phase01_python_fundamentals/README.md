# Phase 1 — Python Fundamentals (Banking Edition)

## Concept
Variables, data types, control flow, functions, comprehensions, string formatting,
file I/O, exception handling basics, and the standard library modules a senior
engineer reaches for daily (`datetime`, `decimal`, `collections`, `itertools`, `re`).

Even at senior level, sloppy fundamentals (using `float` for money, not handling
`None`, off-by-one loops) are what actually break production banking pipelines —
so this phase is not "beginner filler", it's where correctness habits start.

## Banking use case
You've been handed a small CSV extract of daily branch transaction summaries and
asked to write plain-Python (no pandas yet) utilities to: parse it, validate rows,
compute per-branch daily totals, flag suspicious rows, and produce a summary report.

## Python implementation
See `solution/branch_summary.py` for a complete reference implementation covering:
- reading CSV with the `csv` module (not pandas — that's Phase 4)
- `Decimal` for currency arithmetic (never `float` for money — classic interview point)
- custom exceptions (`InvalidTransactionError`)
- dataclasses for a `Transaction` record
- comprehensions, `defaultdict`, `Counter`
- basic `re` validation for account numbers
- a clean `if __name__ == "__main__":` entry point

## Exercises
1. Write `parse_account_number(raw: str) -> str` that validates the format
   `ZA##########` (2 letters + 10 digits) using `re`, raising `ValueError` on failure.
2. Write `total_by_branch(transactions: list[Transaction]) -> dict[str, Decimal]`.
3. Write a function that reads `data/raw/branches_raw.csv` and returns a
   `dict[int, str]` mapping `branch_id -> branch_name`.
4. Implement `is_round_number(amount: Decimal) -> bool` — flags suspiciously
   "round" fraud-adjacent amounts (e.g. exactly 5000.00, 10000.00).
5. Using `itertools.groupby`, group a list of transactions by `account_id`
   (remember: input must be sorted by the group key first — explain why).

## Challenges (senior-level stretch)
- Rewrite your CSV parser to be a generator (`yield`) so it never loads the
  full file into memory — then prove it works on a 2GB hypothetical file by
  reasoning about memory, not by actually creating one.
- Implement a tiny rule-based fraud checker using only `if/elif` chains, then
  refactor it to a list of `(predicate_fn, reason_str)` tuples. Discuss why the
  second version is more senior/maintainable (open-closed principle).
- Handle every plausible malformed row (missing field, wrong type, empty file,
  BOM in header) without crashing the whole run — collect errors, don't just raise.

## Testing
`solution/test_branch_summary.py` — run with:
```bash
pytest phase01_python_fundamentals -v
```
Covers: valid parsing, `ValueError` on bad account numbers, `Decimal` precision
(e.g. `0.1 + 0.2` must NOT silently become float-imprecise), and grouping logic.

## Senior-level interview questions
1. **Why must you never use `float` for money in a banking system?** — Binary
   floating point can't represent many decimal fractions exactly (e.g. 0.1),
   causing cumulative rounding errors across millions of transactions. Use
   `Decimal` (or fixed-point integers, e.g. cents) with explicit rounding rules.
2. **What's the difference between `is` and `==`, and where has this bitten you?**
   — `is` compares identity; `==` compares value (via `__eq__`). Classic bug:
   `if status is "active"` on a dynamically-built string may fail due to string
   interning not applying; always use `==` for value comparisons.
3. **Explain mutable default arguments and why they're dangerous.**
   — `def f(x, acc=[])` reuses the same list object across calls; mutate it once
   and every future call sees stale state. Fix: default to `None`, create fresh
   inside the function.
4. **Generators vs lists — when do you choose one over the other in a data pipeline?**
   — Generators (`yield`) are lazy and memory-constant; use them for streaming
   large files/DB cursors. Lists materialize everything; use them when you need
   random access, multiple passes, or `len()`.
5. **How would you validate a large batch of records without stopping at the
   first error?** — Collect (row_index, error) pairs in a list/generator instead
   of raising immediately; return a structured result (valid_rows, error_rows)
   so callers can decide whether to fail the batch or proceed partially.
