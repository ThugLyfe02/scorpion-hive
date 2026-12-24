# SYNAPSE blind council

After completing a catalog mission, a member can explicitly opt in with
/synapse-council mission:risk-001-v1 consent:true. Two distinct role prompts
(ORACLE, NEMESIS) receive identical fixed question choices, without personal
identity, member answer, or the answer key. Both are the same configured model;
agreement is not independent evidence. Each result is parsed into bounded
integer answer and self-reported confidence, evaluated against the fixed key,
and persisted immediately. The original human answer remains unchanged.
Provider errors or malformed output are unavailable, not losses or synthetic
responses. A partially interrupted council is visible and never retried.

The existing global daily quota and two-request member quota are reserved in
one transaction before sending. No rerolls, no free-form member data, tools,
trading or repository actions. /synapse-result retrieves the stored record
without inference. The records follow profile erasure. Actual xAI access
requires a dedicated approved key, model, request budget and live test; all CI
provider tests use an injected transport. Self-reported confidence is not a
calibration measurement. This is bounded prompted role evaluation, not an
autonomous multi-agent society.
