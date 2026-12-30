# Institutional research health inbox

This is the exact portable receipt contract from Scorpion MFF's institutional research foundation. No orders, trade signals, market data, portfolio values, arbitrary agent tools, or broker credentials are accepted. The inbox verifies HMAC, strict metadata schema, freshness, digest, deduplication and receipt rollback.

Operator setup: provision a separate transport secret (32+ bytes) in a mode-0600 file; use a private mode-0700 directory outside Git. Transfer the MFF-produced signed health envelope through an approved private transport. Run:

```sh
python research_health_contract.py --envelope /private/health.json --transport-key-file /private/transport.key --inbox /private/research-health.sqlite
python -m unittest discover -s . -p test_research_health_contract.py
```

The contract is an operator-run read-only research health inbox. It does not install or launch any remote service, alter existing risk controls, or change execution authority. The HMAC authenticates the transport issuer, not actual broker fills or external dataset rights. Use filesystem permissions and independent key custody. No transport or production deployment is enabled by this commit.
