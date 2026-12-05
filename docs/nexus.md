# NEXUS launch slice

Community state is a separate SQLite database alongside the existing operator inbox. No access to broker, shell, MCP, credentials, external AI or production systems. Member commands are guild-scoped; every command checks guild and admin-only commands require the existing explicit operator allowlist. Profiles are opt-in and default private; leaderboard requires explicit opt-in. A verified founding cohort ordinal must be assigned by an operator; onboarding order is not membership history. No prize or redeemable XP. A member may erase community records; re-enrollment starts from zero and leaderboard points are not transferable. Database backups and Discord records require separate retention handling.

## Launch sequence

1. Run existing Docker Compose with local secrets; enable NEXUS via HIVE_COMMUNITY_ENABLED=true. No paid inference required.
2. Use /initialize and choose a division; campaign is self-reported, not proven invite attribution.
3. /mission offers eight versioned educational challenges, including two fictional CHRONOS cases and a scripted ARENA counterexample. One scored attempt per mission; corrections teach rather than award repeated XP.
4. /passport shows XP, rank, achievements; /privacy enables optional leaderboard display. /forget-me confirm:true removes community data.
5. /genesis-assign only after verifying historical membership roster and member opt-in.
6. /forecast-create defines immutable question, HTTPS resolution source, UTC Unix close time; /forecast locks one probability; /forecast-resolve records operator-attested result after close, with evidence link; /calibration reports Brier score and sample size. No wager or profit claims. Operators should publish objective resolution criteria in prompt; source contents are not independently validated.
7. /community-metrics shows opted-in activation, weekly contributors, exact D7/D30 day-window activity with mature denominators and self-reported campaigns. It does not measure total Discord joins or conversion.

## Next gates

Live Discord command smoke test and button interaction test with a non-operator; database migration and backup restore tests; dependency and workflow pinning; rate limiting and retention policy before broader launch. Real historical replay requires approved point-in-time data and upstream integration; no duplication of trading engines. Real agent-versus-human evaluation, Grok, native embedded Activity, share card rendering and verified campaign attribution remain follow-up work. Eight authored missions are fixed educational examples, not live market data or AI performance.

## Cooperative progression and feedback

/community-progress shows aggregate completed lessons, unique contributors and catalog coverage against an initial target of 20; the goal has no expiration or artificial scarcity. /debrief provides a private next-step recommendation and calibration summary. /share-passport produces an identity-free private embed for voluntary sharing (not a rendered image or signed professional credential). /feedback accepts up to two bounded submissions per 24 hours from opted-in members; /feedback-queue and /feedback-ack are operator-only. Queue capacity 200 pending items, at most five per view. Feedback is untrusted text, never an execution command; it is removed with community profile erasure. The current launch catalog does not yet have real historical market data, a live AI opponent or automatic PR generation.
