# OMEGA V7 fixed-policy research jobs

Explicit founder-only queue/run/inspect/cancel commands. Four outstanding jobs,
one active lease, one dedicated research thread. SQLite durable state; after
authenticated gateway startup, interrupted jobs are marked interrupted rather
than replayed. The runtime assumes a single gateway process on the volume.
No shell, user-provided executable, external model, capital or promotion.

108 fixed decision policies are selected on a deterministic development
partition, then compared on disjoint held-out synthetic inputs against a
fixed baseline. Risk-first ranking penalizes proceeding with unsupported
assumptions, then correctness and unnecessary abstention. Reports include
exact dataset digests, decisions evaluated, matched case regressions and
candidate eligibility for review. The fixtures and policy family share
authored rules: this tests mechanics and reproducibility, not generalization
to unknown market regimes or superiority of AI. The dedicated thread avoids
occupying the default I/O pool, but does not remove Python GIL or CPU contention.

The separate WAL snapshot-read change is independently tested for concurrent
reader/writer progress; no changes to existing write transactions. Matched
counterfactual measurements compare the former writer-reserving read mode
with the new query-only snapshots.
