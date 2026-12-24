# NEXUS IX / cooperative expeditions

The Fracture, Phantom Protocol and Eclipse Directive are authored fictional
three-chapter mysteries. Two or three real opted-in members form a crew.
Each member has a distinct role, private clues, one voluntary clue reveal and
one locked vote per chapter. Unstaffed role clues are explicitly marked archive,
not simulated members. The last vote advances the chapter atomically. Ties
produce a recorded uncertainty outcome, not artificial consensus. Prior
outcomes are visible in the dossier; no answer keys before resolution.

Use NEXUS -> Expeditions or /expedition hub. Create a room, share the generated
code with one or two other members, join, launch, reveal clues, vote and refresh.
Anyone in the crew can launch once at least two joined. No join after launch.
One active crew per member, twelve active rooms globally, two-hour session
expiry, bounded archived rooms. Expiry is not a reward timer or punishment;
participation seals are permanent once awarded, separate from XP, earned at
most once per episode for completing every chapter. No money or trading.

State persists in the existing community SQLite database. Profile erasure
removes identities, votes and seals; anonymized previously resolved authored
chapter outcomes remain. Existing launch panel custom IDs are untouched.
One grouped command uses the remaining top-level slot. Do not add new
top-level commands without consolidation and full tree qualification.

## Linked Terminal
The same crew state, private clues, locked votes, archives and seals are available through the authenticated member API and linked browser interface. The browser never submits actor IDs or awards seals locally. CI exercises a full three-chapter session across two independent browser contexts, with real SQLite state and simulated Discord membership. Profile erasure and crew reconciliation share one transaction. The live Discord Activity still requires public HTTPS and an actual SDK/client acceptance test.

## Mirage Vault and Constellation
Three solo evidence-chain mysteries contain four individually inspectable exhibits and one locked verdict. All exhibits must be inspected before a verdict. Completion unlocks a permanent participation seal, even for an incorrect answer, with a factual educational debrief. No repeat XP or score farming. The Constellation combines distinct current opt-in crew or solo completion holders; one member counts once. Historical anonymous lore milestones remain unlocked after erasure; individual completion records cascade with the profile. No scarcity, countdown rewards, public identity disclosure, or wagering. The grouped /expedition command includes vault, dossier, inspect, verdict and constellation. 

The linked web Terminal also includes the Vault, per-exhibit decryption, locked verdict, both seal types, and an accessible Constellation map. All state is shared with Discord; the browser cannot submit identities or mint rewards. CI validates member isolation and cross-browser aggregate unlocks. No separate backend, external inference, or payment required.

## Launch upgrade
All five existing persistent launcher IDs remain registered. The new panel adds three public buttons for Expeditions, Mirage Vault and Constellation. Existing messages continue functioning; the updated appearance requires a founder to explicitly publish a replacement with /hive-launch-panel confirm:true in the configured NEXUS channel. Pin it if permitted and manually remove the outdated panel after qualification. The runtime does not automatically post or ping users. The full configured command tree now uses all 100 top-level slots; further commands must be grouped or consolidated.
