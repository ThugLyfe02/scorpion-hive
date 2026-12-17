# Genesis Eclipse — cooperative campus encounter

After the existing campus relay completes, a classified three-phase encounter becomes available. Two distinct connected pilots occupy different violet pylons to accumulate a shared breach charge. The room simulates regular attacks: warning circles lock to the players' server-owned positions, then resolve after sixteen ticks. Move outside their radius and return to continue channeling. Downed pilots cannot move, but an active teammate can revive them by approaching. Losing all active pilots resets the encounter. With fewer than two connected pilots the encounter pauses. Phase and victory are room-local, not official reward or Passport outcomes.

All three pylon pairs sit in walkable locations. The browser renders the core, phase progress, pylon glows, telegraphed blasts, shield health and revive markers from server snapshots. Existing control protocol, relay and Convergence award remain unchanged. No new dependencies or external services.

The encounter state is intentionally not restored from persistent position checkpoints. Tests exercise three phases, damage avoidance, revival, solo exclusion, disconnect pause, valid node geometry and one-time victory metrics. Unit tests reposition synthetic pilots directly; a full real-client cooperative encounter, mobile hardware and live Discord acceptance are still required.
