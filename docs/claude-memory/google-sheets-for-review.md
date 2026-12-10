---
name: google-sheets-for-review
description: "Ahmed wants review sheets as Google Sheets, not local xlsx"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2309b1cc-3e4b-4e20-8f67-8f5f1634eee2
  modified: 2026-12-09T15:00:55.229Z
---

Make review/comment sheets as Google Sheets (Drive connector), not just a local .xlsx.

**Why:** Ahmed, 9 Dec 2026: "google sheet banaya karo" after getting an xlsx of Exa signals to comment on.

**How to apply:** Build the xlsx locally if handy, then upload via Drive `create_file` with a sha256 file reference (it converts and keeps formatting), verify with get_values, and send the link.
