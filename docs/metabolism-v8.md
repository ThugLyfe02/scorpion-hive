# METABOLISM / CASSANDRA V8

Arena execution now uses a fixed child process with an explicit environment
allowlist, no database or token arguments, a wall deadline, CPU and output
limits, and lower scheduling priority. The parent owns the lease and database.
No user-controlled command, script, module or path is accepted. This provides
process-level CPU separation, not a security sandbox or independent container.
The outer Docker limits still apply; host-level performance isolation and
kill-on-parent-death behavior require further qualification.

A separately authored fixed perturbation suite deliberately challenges the
V7 candidate beyond its original grid. It includes collapsing confidence,
borderline spread/depth and combined evidence degradation. A perfect V7
score does not imply passing these assumptions. Stress output is a distinct
artifact and never promotes the candidate. This is authored educational
evidence, not independent market validation.

## Shared admission
Arena, candidate replay and revision now share one non-queuing admission slot. A busy request is rejected before claiming a durable job. Cancelling a Discord interaction does not release the slot until the actual thread completes. /hive-lab summary exposes bounded process-local admission counters. This controls executor backlog, not all gateway CPU usage or provider work.
