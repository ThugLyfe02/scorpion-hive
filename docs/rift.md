# RIFT / real-time extraction

The AFTER DARK arcade now also includes a genuine continuous-movement Canvas
game. Open the Terminal's RIFT Arcade tab (no linked session needed). Start
with Resume. Hold WASD/arrows or on-screen direction controls; two concurrent
direction holds permit normalized diagonal movement. Dash with Space/Shift
or the Dash button; short invulnerability and cooldown are simulation-based.
Escape pauses. A camera follows the ship across a world larger than the
viewport; mobile uses a more compact square viewport. Collect all gold
signal cores, avoid moving red drones, then reach the unlocked extraction gate.
There are three distinct sectors, each with its own layout and patrols.

Simulation uses bounded 60Hz fixed-step updates; render uses requestAnimationFrame.
Swept substeps and circle/rectangle collision prevent passing through walls.
Frame catch-up is capped, focus loss and leaving the panel pause gameplay,
and controls clear on release/cancel. The pure engine has deterministic
input replay tests, collision, damage, cooldown, extraction and map
reachability coverage. Browser tests hold and release movement, dash,
pause and leave at desktop/mobile/compact viewport widths.

This version is intentionally local, unranked, and does not mint official
Passport seals or XP from client-side scores. No network requests, extra
game dependency, external assets, provider credentials, or backend changes.
It is a 2D single-player action game, not a live multiplayer/3D simulation.
Existing four persistent turn-based arcade games and TRIAD remain unchanged.
Use the compiled Terminal artifact on a local static server for standalone
play, or the existing HIVE Terminal host. Discord Activity deployment still
requires configured public HTTPS and real client/device qualification.
