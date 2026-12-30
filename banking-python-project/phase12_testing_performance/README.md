# Phase 12 — Testing & Performance

## Concept
Systematic testing (`pytest`, fixtures, parametrization, property-based testing with
`hypothesis`) and performance work (profiling, vectorization, benchmarking) applied
across everything built in Phases 1–11 — the discipline that makes a codebase trusted
in production.

## Banking use case
Harden the fraud-scoring pipeline: comprehensive test suite (unit, integration with a
test Postgres schema, property-based tests for the Money/Decimal logic), then profile
and speed up the slowest step (likely feature engineering) using vectorization and
caching.

## Python implementation
See `solution/`:
- `conftest.py` — shared fixtures: a transactional test-DB connection (rolled back
  after every test), sample DataFrames, a frozen `datetime` fixture
- `test_property_based.py` — `hypothesis` tests, e.g. "for any two `Money` values,
  addition is commutative" and "fee calculation is never negative"
- `profiling.py` — `cProfile`/`snakeviz` and `line_profiler` usage on the Phase-8
  feature pipeline, identifying the actual bottleneck (not guessing)
- `benchmarks/test_perf.py` — `pytest-benchmark` tests asserting the optimized feature
  pipeline stays under a latency budget (regression-proofing performance, not just
  correctness)

## Exercises
1. Write parametrized tests (`@pytest.mark.parametrize`) covering every branch of the
   fee-calculation logic from Phase 3 (ATM, POS, EFT, edge cases like zero amount).
2. Write a `hypothesis` property test for the `Money` value object (commutativity of
   addition, no negative results from valid inputs, rounding always to 2 decimals).
3. Profile the Phase-8 feature pipeline with `cProfile`; identify the top 3 costliest
   function calls and optimize the worst one (likely a `.apply()` to vectorize).
4. Add `pytest-benchmark` to lock in the improved performance as a regression test
   (fails CI if someone reintroduces a slow `.apply()` later).
5. Achieve >85% test coverage on `phase06`–`phase09` modules using `pytest-cov`;
   identify and justify any deliberately untested lines (e.g. defensive branches).

## Challenges (senior-level stretch)
- Use `hypothesis` to fuzz the Phase-6 pydantic validators with generated malformed
  inputs, finding at least one edge case your hand-written tests missed.
- Set up test database isolation using nested transactions/savepoints so the full test
  suite can run in parallel (`pytest-xdist`) without tests interfering with each other.
- Profile memory (not just time) usage of the Phase-8 feature pipeline with
  `memory_profiler` or `tracemalloc`, and reduce peak memory by processing in chunks.

## Testing
This phase *is* the testing phase — `pytest phase12_testing_performance -v --cov` is
itself the deliverable; also re-run the full project's test suite and report overall
coverage.

## Senior-level interview questions
1. **What's the value of property-based testing over example-based unit tests?** —
   it generates many (including adversarial/edge-case) inputs automatically, checking
   invariants hold generally rather than only for the specific examples you thought of.
2. **How do you profile a "slow" pipeline instead of guessing where the bottleneck is?**
   — use `cProfile`/`line_profiler` to measure actual time spent per function/line;
   optimizing based on intuition alone frequently targets the wrong code.
3. **Why use fixtures with transaction rollback for DB tests instead of a fresh test
   DB per run?** — much faster (no schema recreation per test) while still guaranteeing
   test isolation, since each test's changes are rolled back after it completes.
4. **What does 100% test coverage NOT guarantee?** — it only means every line executed
   at least once, not that every logical branch/edge case or input combination was
   exercised meaningfully; coverage is a floor, not proof of correctness.
5. **How do you prevent a performance regression from silently creeping back in?** —
   benchmark tests with an asserted latency/throughput budget in CI (`pytest-benchmark`
   with `--benchmark-max-time` or explicit assertions), so a slow change fails the build.
