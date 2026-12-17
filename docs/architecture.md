# Genesis boundary and reuse inventory

Verified source: ThugLyfe02/scorpion-mff-stack README describes existing Discord trading ingestion, parser, order state machine, broker adapter, risk governor, watchdog, TCA, replay and fuzzing. Do not duplicate or import these into HIVE. Keep separate bot credentials and guild/channel policies. Future integration is a reviewed, sanitized read-only event feed; no direct broker connection.

Ryan's scorpion-stock-finder README could not be read with current connector access. No claim of complete reuse audit; do not implement trading or strategy functionality until that audit is possible.

This slice implements durable proposal intake only: no autonomous execution, spawning, Grok calls, shell or MCP. SQLite is a single-node choice to avoid paid infrastructure and distributed complexity. Next step: independently reviewed bounded research worker with no tools, explicit cost budget, then adapter contracts and qualification. No automatic production deployment. Do not send confidential content in proposals; local DB is not encrypted by application. Operator IDs and guild ID are externally configured. Pause is persistent; resumption requires an explicit future operator procedure. No public ports needed.
