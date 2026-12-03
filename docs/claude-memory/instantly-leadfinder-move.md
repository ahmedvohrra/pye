---
name: instantly-leadfinder-move
description: Leads already in an Instantly Lead Finder list must be MOVED into a campaign; POST /leads with skip_if_in_workspace returns an id but adds nothing
metadata:
  node_type: memory
  type: feedback
  originSessionId: fd214275-840b-4f75-b5d7-5a8e875c6ef3
  modified: 2026-11-25T13:57:03.029Z
---

Leads that came from Instantly's own Lead Finder already sit in a workspace list. Uploading them to a campaign with `POST /api/v2/leads` + `skip_if_in_workspace` returns the existing lead's id (looks like "added") but leaves them in the list, not the campaign. Found 2026-11-25: 7 H leads read back 0/7.

**Why:** a success response is not proof; only a read-back caught it.
**How to apply:** for Lead Finder leads use `POST /api/v2/leads/move` (list_id + contacts → to_campaign_id), then PATCH each lead's `custom_variables`, then read back campaign + payload. Same for the 11 SpotOn Lead Finder leads. See [[instantly-pixel-lp]].
