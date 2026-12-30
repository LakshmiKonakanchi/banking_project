# Phase 11 — Real-Time Python Processing (async/concurrency)

## Concept
`asyncio`, threads, and processes — when to use each, and how to build a simulated
real-time processing loop in pure Python without requiring Kafka/Spark infrastructure.
Understanding the GIL and choosing the right concurrency model is a recurring senior
interview topic.

## Banking use case
Simulate a real-time transaction stream (a Python generator/queue standing in for
Kafka) that must be: fraud-scored concurrently (I/O-bound — calls the Phase 10 scoring
API), and CPU-bound feature computations done in parallel across cores — all while
keeping per-transaction latency low and throughput high.

## Python implementation
See `solution/`:
- `stream_simulator.py` — an `asyncio.Queue`-based producer that emits transactions
  at a configurable rate, simulating a live feed
- `async_scorer.py` — an `asyncio` consumer using `httpx.AsyncClient` +
  `asyncio.gather`/`asyncio.Semaphore` to fraud-score many transactions concurrently
  without overwhelming the scoring API
- `thread_vs_process.py` — the same CPU-bound feature computation implemented with
  `ThreadPoolExecutor` vs `ProcessPoolExecutor`, benchmarked, to show the GIL's effect
  on CPU-bound vs I/O-bound work
- `backpressure.py` — a bounded queue demonstrating backpressure (producer blocks when
  consumer falls behind) instead of unbounded memory growth

## Exercises
1. Build the async producer/consumer pair; score 500 simulated transactions
   concurrently with a `Semaphore(20)` limiting in-flight requests.
2. Benchmark `ThreadPoolExecutor` vs `ProcessPoolExecutor` on a CPU-bound feature
   calculation (e.g. computing many rolling statistics) — explain the result via the GIL.
3. Implement a bounded `asyncio.Queue` and demonstrate backpressure by making the
   consumer artificially slow and observing the producer blocking.
4. Add graceful shutdown: on `SIGINT`, stop accepting new transactions, drain the
   queue, and exit cleanly instead of losing in-flight work.
5. Measure and log per-transaction latency (p50/p95/p99) through the simulated pipeline.

## Challenges (senior-level stretch)
- Implement a simple sliding-window rate limiter (token bucket) in front of the scoring
  API calls so a burst of transactions doesn't exceed a set requests/second budget.
- Simulate a partial outage (scoring API randomly times out 10% of the time) and
  build a dead-letter queue for failed items to be retried later rather than dropped.
- Compare this asyncio-based simulation conceptually to a real Kafka consumer group
  (partitions, consumer offsets, at-least-once vs exactly-once) — written analysis, no
  Kafka install required.

## Testing
`pytest phase11_realtime_processing -v` uses `pytest-asyncio`; tests the semaphore
actually caps concurrency (patch the scoring call to record max concurrent invocations);
tests backpressure blocks the producer under a slow consumer; tests graceful shutdown
drains the queue.

## Senior-level interview questions
1. **What is the GIL, and how does it affect your concurrency choice in Python?**
   — the Global Interpreter Lock allows only one thread to execute Python bytecode at
   a time; threads help for I/O-bound work (they release the GIL during I/O wait) but
   not CPU-bound work, where you need `multiprocessing`/`ProcessPoolExecutor` instead.
2. **When would you choose `asyncio` over threads for I/O-bound concurrency?** —
   `asyncio` scales to far more concurrent I/O operations with lower overhead (no
   per-thread stack/OS context switching) when the whole call chain can be async;
   threads are simpler when integrating with blocking libraries you can't avoid.
3. **What is backpressure, and why does an unbounded queue in a streaming pipeline
   become dangerous?** — if producers outpace consumers with no bound, memory grows
   unboundedly and the process eventually crashes/OOMs; a bounded queue forces the
   producer to slow down (or explicitly drop/redirect) instead.
4. **How do you achieve graceful shutdown in a long-running async worker?** — catch
   the shutdown signal, stop pulling new work, let in-flight tasks finish (or time-box
   them), and only then exit — never kill mid-transaction in a banking context.
5. **At-least-once vs exactly-once processing — why is exactly-once so hard, and what
   do real systems do instead?** — network/consumer failures can cause reprocessing;
   true exactly-once requires idempotent writes (dedup keys) at the sink, since the
   messaging layer itself typically only guarantees at-least-once delivery.
