---
name: millionverifier-account
description: "The paid MillionVerifier account (our API key's credits) is registered to jdugger@mypyepos.com, not jegil@ and not ahmedarkham@gmail.com"
metadata:
  node_type: memory
  type: reference
  originSessionId: fd214275-840b-4f75-b5d7-5a8e875c6ef3
  modified: 2026-12-05T15:12:10.934Z
---

MillionVerifier paid account email: **jdugger@mypyepos.com** (Ahmed, 2026-12-05). ahmedarkham@gmail.com is a separate free account (new app shows 0 credits). jegil@mypyepos.com has no MV account.

On 2026-12-05 the API key showed 1 credit vs 4,681 on 2 Dec, after MillionVerifier moved to its new app (app.millionverifier.com, workspaces, new API keys); only 34 used by us. Ahmed logged in on 2026-12-05: about 4,000 credits are there, not lost. Cause: MV's platform change broke the old key. New key put in `.env` on 2026-12-05 and tested: 4,670 credits via the API. Still to do: change the password (it was sent in plain text to support). Related: [[ask-before-each-spend]].
