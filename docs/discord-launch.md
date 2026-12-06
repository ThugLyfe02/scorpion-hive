# Discord launch: one runtime, one database

No paid VM is necessary for local testing. The bot is the identity issuer. Linked Terminal uses a single-use 256-bit code (2 minutes), exchanged for a 30-minute bearer session, held only in memory by the browser. The server stores hashes, not raw credentials, and checks actual guild membership through Discord REST on every member API request. A member can revoke access with /terminal-revoke or logout. Profile erasure cascades. This is explicit Discord-issued pairing, not OAuth or Discord SDK authentication; a code is a bearer credential, never share it. No operator API exists. The SDK ready handshake is separately tested in Discord. Practice mode stays independent; browser practice does not mint official XP. API only accepts JSON, bounded body, concurrent processing cap, no CORS, no query tokens. Reverse proxy should add TLS, request rate limits and disable body/Authorization logging. No external host setup or live Discord test has been performed.

## Local smoke
1. Clone and check out genesis/control-plane. Populate protected .env with DISCORD_BOT_TOKEN, DISCORD_GUILD_ID, HIVE_OPERATOR_IDS, HIVE_DB_PATH=/data/hive.sqlite3, HIVE_COMMUNITY_ENABLED=true. Leave Grok off initially.
2. Run docker compose run --rm --build hive python -m hive.doctor.
3. From terminal/: npm install, npm test, npm run build. Return to repo root.
4. docker compose -f compose.yaml -f compose.terminal.yaml up --build -d
5. docker compose logs -f hive. Verify command sync. /nexus -> join division -> /mission -> /passport.
6. Open http://127.0.0.1:8080 on the host. Run /terminal-link in the authorized guild; paste the ephemeral code in Linked Member. Compare official passport against Discord, answer one official mission, verify XP in both; test /terminal-revoke. Do not put codes in chat, URLs or screenshots.
7. With two non-operator accounts, operator /war-create, join different slots, share clues voluntarily in the server, vote, refresh, operator /war-close. Test access denial from an unauthorized account. Rooms use explicit refresh, not push; only the operator may close after all votes with >=2 members or after deadline.

## Embed in Discord
Publish the same service through a controlled HTTPS reverse proxy on an existing host or approved tunnel. Do not expose SQLite, Docker or credentials. Public URL must serve both / and /api on the same origin; static-only hosting will not synchronize. In Discord Developer Portal application 1578104245343752202, Activities > URL Mappings: prefix / -> exact HTTPS destination hostname (no scheme if portal expects hostname). Enable Activities after mapping; follow current private Activity tester restrictions. Keep Interactions Endpoint blank for Gateway bot. Test in a separate authorized guild only if configured guild ID matches that guild. User/host authorization, URL mapping and live authentication are required before release. For a public launch create privacy policy and terms, test real Discord clients, lock dependencies, establish backup/restore, and configure proxy abuse controls. This PR does not configure the portal, purchase a domain, create hosting or start the bot.

## Operations
Founder events are an internal board, not native Discord Scheduled Events. Atlas includes consented findings and active lessons, no private links. DNA reports individual sample counts, not a validated aptitude score. Cooperative votes are educational, not capital decisions. Room status is refreshed manually. No real historical market data, live AI opponent or autonomous agent fleet supplied.

CI includes a real HTTP + two Chromium browser-context fixture using temporary profiles and a fake guild-membership verifier. It validates the same production member API, browser code and database, including cross-surface score state, account isolation, shared room refresh, token replay denial and no browser storage. This is not authenticated Discord transport or actual membership verification.
