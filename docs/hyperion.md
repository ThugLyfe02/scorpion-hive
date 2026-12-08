# HYPERION / matched local load evidence

The CI benchmark executes three matched conditions, each on fresh isolated
databases with identical synthetic membership and educational workload:
serial, four concurrent worker threads, and the same four concurrent workers
with bounded diagnostic contention. Three repeats, 64 member journeys per
condition by default. A journey includes a first mission answer, exact replay
and passport read. All cases assert exact persisted XP and one first attempt
per member. Setup is excluded. Report records measured throughput, median,
nearest-rank p95 and maximum end-to-end journey latency, plus environment.
The JSON artifact is produced by actual execution, not embedded numbers.

Use python -m hive.benchmarks on the deployment host to establish its own
baseline without touching live member data. Never treat GitHub-hosted timings
as Mac performance or as live Discord, model or order latency. CI gates
correctness, not a universal wall-clock threshold: runner contention varies.
Future release promotion needs matched host measurements and a predeclared
regression budget. No synthetic user is added to production.
