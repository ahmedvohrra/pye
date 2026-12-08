---
name: exa-two-accounts
description: "Two Exa accounts: the Claude connector, and an API key in .env as EXA_API_KEY for account ahmedassylum@gmail.com"
metadata:
  node_type: memory
  type: reference
  originSessionId: 2309b1cc-3e4b-4e20-8f67-8f5f1634eee2
  modified: 2026-12-05T15:29:46.184Z
---

Two Exa accounts, each with its own 10 USD free credit a month (resets on the 1st).
- The Claude Exa connector (web_search_exa tool): no key, balance only on the Exa dashboard.
- `EXA_API_KEY` in `gtm/pye/.env`: account ahmedassylum@gmail.com (Ahmed, 2026-12-05). Use the build-with-exa skill (`.agents/skills/build-with-exa`) for API calls.

Ask before each spend still applies [[ask-before-each-spend]]. Best use so far: finding an owner's published email or the domain's email format on catch-all domains (docs/EXA-SOURCE.md).
