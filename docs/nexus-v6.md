# NEXUS V6 / linked collective experiences

The same authorized member API now serves official transfer assessments,
human-reviewed community lesson practice, and aggregate collective progress.
These are the existing canonical SQLite methods, not duplicate scoring engines.
Identity is server-derived; no answer keys returned before submission. Lessons
respect live consent and retirement. Browser practice remains unsigned and
separate from authoritative assessments.

War Room now offers explicit optional 15-second refresh while the linked panel
is visible and the browser tab is active. No additional request while an action
is busy. Auto-refresh stops on logout, navigation to another linked action,
leaving the panel, or room closure/expiry. Each request rechecks membership.
This is bounded polling, not WebSocket push. Manual refresh remains available.

CI browser fixtures exercise transfer, progress, lab empty state, room refresh
controls, existing shared state, isolation and replay denial. These are local
HTTP fixtures with fake Discord membership; actual embedded Discord client
validation and public HTTPS hosting remain outstanding. No founder endpoint
or provider credential is exposed to the browser.
