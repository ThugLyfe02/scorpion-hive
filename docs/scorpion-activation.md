# Scorpion Capital — activation profile

This private-repository deployment profile uses the identifiers supplied by the founders. They are configuration, not credentials. Live membership, channel existence and permissions must still be verified by the Discord API.

- Application: 1578104245343752202
- Guild: 1327179093078310993
- Operators: 308136688167944192 (Ben), 862166315522195456 (Ryan)
- Entry channel: 1579174019540717609 (#nexus)

## Phase A: Discord-native launch

On an authorized computer with Docker running, check out genesis/control-plane and create .env from .env.example **only if no existing .env is present**. Store the existing bot token locally in DISCORD_BOT_TOKEN. Never commit the token, paste it into chat, or print rendered Compose configuration with real credentials. The overlay supplies all four IDs and enables community commands; Grok and the public Terminal stay disabled.

    docker compose -f compose.yaml -f compose.scorpion.yaml run --rm --build hive python -m hive.doctor
    docker compose -f compose.yaml -f compose.scorpion.yaml up -d --build
    docker compose -f compose.yaml -f compose.scorpion.yaml logs --tail=50 hive
    docker compose -f compose.yaml -f compose.scorpion.yaml exec hive python -m hive.livecheck

Confirm livecheck succeeds. In #nexus, Ben or Ryan runs /hive-launch-panel confirm:true. Pin the resulting post if permitted. Check that an ordinary member can open Enter NEXUS and complete a mission, and cannot publish the launcher or use operator actions. The bot needs channel access, send messages, embed links, and read history; do not grant Administrator. Do not change existing category permissions merely to make the channel read-only.

Stop: docker compose -f compose.yaml -f compose.scorpion.yaml stop
Do not use down -v: the named data volume holds community progress.

## Phase B: linked Terminal and Discord Activity

After Phase A succeeds, use compose.yaml, compose.scorpion.yaml, then compose.terminal.yaml in that order to enable the bundled loopback Terminal. Establish an approved HTTPS reverse proxy serving both frontend and API before external exposure. The profile deliberately suppresses the public Terminal URL; supply the actual verified HTTPS origin through a separate local override only after it exists. See discord-launch.md. No Grok keys required for native or linked educational features.

## Phase C: AI

Only enable Grok through a deliberate local override after authorized API access, model entitlement and budget controls. This profile does not spend money or activate external inference.

The application identity guard refuses a mismatched bot before command synchronization. Nothing in this configuration creates Discord channels, posts messages, provisions hosting or starts a live process automatically.
