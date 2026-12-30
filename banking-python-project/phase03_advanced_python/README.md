# Phase 3 — Advanced Python (OOP, decorators, generators, context managers, typing)

## Concept
The tools that separate "can write scripts" from "can design systems": classes with
proper encapsulation, dataclasses, decorators for cross-cutting concerns (timing,
retry, caching), generators/iterators for lazy pipelines, context managers for
resource safety, and static typing (`typing`, `mypy`) for catching bugs before runtime.

## Banking use case
Build a small `TransactionProcessor` framework: a class hierarchy for different
transaction types (ATM, POS, EFT, Transfer) that share validation logic but differ in
fee calculation; a `@retry` decorator for flaky "core banking API" calls; a
`@timed` decorator for profiling; a context manager that guarantees a DB connection
(or a processing "batch") is always closed/committed even on error.

## Python implementation
See `solution/transaction_framework.py`:
- Abstract base class `Transaction` (ABC) with subclasses `AtmTransaction`,
  `PosTransaction`, `EftTransaction`, each implementing `calculate_fee()`
- `@dataclass(frozen=True)` for immutable value objects (e.g. `Money`)
- A `retry(max_attempts=3, backoff=1.5)` decorator using `functools.wraps`
- A generator-based `batch_reader(path, batch_size=500)` that yields chunks
- A custom context manager `TransactionBatch` (`__enter__`/`__exit__`) that commits
  on success and rolls back + logs on exception
- Full type hints, checked with `mypy --strict`

## Exercises
1. Implement the `Transaction` ABC and three subclasses; write a `process_all()`
   function that works polymorphically without `isinstance` checks.
2. Implement `@retry` as a parameterized decorator (decorator factory).
3. Implement `batch_reader` as a generator; prove with a test it never materializes
   the whole file (patch `open` and count read calls, or reason via `sys.getsizeof`).
4. Write a context manager two ways: class-based (`__enter__`/`__exit__`) and
   function-based (`@contextlib.contextmanager`) — same behavior, compare readability.
5. Add type hints to every function in this phase; run `mypy` and fix all errors.

## Challenges (senior-level stretch)
- Implement a decorator that caches results by argument (poor-man's `functools.lru_cache`)
  but with a TTL (time-based expiry) — needed for caching FX rates in Phase 10.
- Use `__slots__` on the `Money` dataclass and explain the memory/perf tradeoff at scale
  (millions of transaction objects in memory during a batch job).
- Implement the transaction hierarchy using composition (a `fee_strategy` object) instead
  of inheritance; discuss when composition beats inheritance (interview favorite).

## Testing
`pytest phase03_advanced_python -v` — covers polymorphic dispatch, retry decorator
(mock a flaky function failing twice then succeeding), generator laziness, and context
manager rollback-on-exception behavior.

## Senior-level interview questions
1. **When do you choose composition over inheritance?** — when behavior varies
   independently of type/needs to change at runtime, or to avoid deep fragile
   hierarchies; "favor composition over inheritance" as a default bias.
2. **What problem do context managers solve that `try/finally` doesn't already solve?**
   — they don't solve a new problem, they package `try/finally` into reusable,
   testable, composable units (and support `with a, b:` nesting cleanly).
3. **Explain the difference between a generator and an iterator.** — every generator is
   an iterator; a generator is created via a function with `yield` (or a generator
   expression), automatically implementing `__iter__`/`__next__` and maintaining state
   between yields.
4. **Why use `@dataclass(frozen=True)` for a `Money` value object?** — immutability
   prevents accidental mutation bugs (e.g. shared reference silently changed),
   makes objects hashable/usable in sets, and models "value" semantics correctly.
5. **What does `mypy --strict` catch that you wouldn't catch by testing?** — type
   mismatches on paths not exercised by your current tests (e.g. an `Optional[str]`
   passed somewhere expecting `str`), before the code ever runs.
