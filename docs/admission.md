HIVE_WRITE_ADMISSION=adaptive enables per-database FIFO writer admission.
Baseline is the default. The first matched benchmark improved busy p95
but reduced quiet throughput. Keep the feature opt-in pending repeated
qualification. Admission is per process and does not coordinate hosts.
Inspect store.admission.metrics() for queue size, rejects, limit and
adjustments. No transaction is automatically replayed. Return to baseline by
removing the environment variable and restarting the service.
