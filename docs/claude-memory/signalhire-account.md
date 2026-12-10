---
name: signalhire-account
description: SignalHire API key in pye/.env as SIGNALHIRE_API_KEY (account ahmedassylum@gmail.com); 10 credits on 2026-12-10; ask before spending
metadata:
  node_type: memory
  type: reference
  originSessionId: fd214275-840b-4f75-b5d7-5a8e875c6ef3
  modified: 2026-12-09T19:39:11.070Z
---

Ahmed gave a SignalHire API key on 2026-12-10, account ahmedassylum@gmail.com. Stored in `pye/.env` as `SIGNALHIRE_API_KEY`. Never print it.

- Free credit check: `GET https://www.signalhire.com/api/v1/credits`, header `apikey`. Returned `{"credits":10}` on 2026-12-10 (looks like a trial: 5 items/minute limit).
- Lookup: `POST https://www.signalhire.com/api/v1/candidate/search` with `items` (LinkedIn URL, email or phone). Needs `callbackUrl` unless `withoutWaterfall: true` (sync, may return fewer contacts). Docs: https://docs.signalhire.com/llms.txt
- Docs say credits are spent per successful match; they do not say whether email and phone cost differently.

Same rules as [[lusha-account]]: ask before spending any credit, and extract phone numbers only when Ahmed says so. Keep the tool on our side; SDRs get the finished rows, not the account.
