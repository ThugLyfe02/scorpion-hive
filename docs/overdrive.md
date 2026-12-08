# AFTER DARK / OVERDRIVE

RIFT adds three vessel loadouts (Phantom speed, Aegis integrity, Nemesis fast pulse),
hunting drones with line-of-sight sensing, bounded cooldown-based pulse combat,
and a fourth Nemesis Core sector. Recover cores to disable the boss shield.
The boss has two phases, visible telegraphs and radial projectile bursts.
Extraction requires cores and boss defeat. Original three sectors remain.

Original procedural 2D Canvas visuals: sector palettes, beveled walls, animated
crystals, illumination gradients, ship trails, pulse rings, particle effects,
mini-map and high-DPI rendering capped at 2x. Reduced-motion preference reduces
decorative animation. WASD/arrows, F/J pulse, Space/Shift dash or held touch
controls. Loadout changes require explicit sector restart.

GRAVITY ZERO is a distinct real-time two-lap flight time trial with two tracks,
momentum, drag, braking, regenerating boost, ordered checkpoints, boundary
impacts and penalties. A completed eligible session best becomes a translucent
ghost. The record is local to the page session, bounded to 3,600 samples, and
not an official achievement. No backend scoring, multiplayer or online ranking.

Both games pause on tab/focus loss or navigation, have deterministic fixed-step
simulation and unit/browser coverage. No added dependencies, external assets,
model calls, or paid infrastructure. Real Discord embedded Activity and mobile
hardware acceptance remain separate deployment work. No claim of 3D, real
physics fidelity, measured frame rate or community engagement improvement.

Additional polish: original optional synthesized sound cues, fullscreen where supported, local sector best and extraction report, and finite-geometry checks across every renderer including boss phases. No audio plays automatically. Browser focus loss or leaving RIFT disables sound. Local session times are not verified scores.

Full-path qualification initially exposed a third-sector defeat and a narrow racing circuit controller stuck before its first gate. Gameplay now restores one integrity point per newly collected core, capped by loadout, and race gate qualification spans the rendered track width. The regression pilot follows a curved centerline rather than attempting straight chords at full thrust. Original failure remains in GitHub Actions history. Full traversal tests require real engine inputs, without teleporting or disabling damage.

The initial final-boss test pilot spent its dash at projectile release and was defeated before the last two hits. The revised regression pilot maintains a larger orbit and dashes when a projectile is nearby. The boss's damage, health and phase timings are unchanged. A successful deterministic pilot is evidence of a playable path, not a guarantee of difficulty balance for all players.
