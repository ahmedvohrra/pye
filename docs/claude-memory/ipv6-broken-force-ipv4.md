---
name: ipv6-broken-force-ipv4
description: "Ahmed's connection has broken IPv6; Python requests waits 10s per page unless forced to IPv4"
metadata:
  node_type: memory
  type: project
  originSessionId: fd214275-840b-4f75-b5d7-5a8e875c6ef3
  modified: 2026-12-08T18:45:05.784Z
---

On Ahmed's PC IPv6 does not work. Python's requests tries IPv6 first and waits about 10s on every request before falling back, so a page takes 11s instead of 1s (curl is fine, it races both). Found 2026-12-08: a 573-site email scrape ran 8+ hours and the cash scan "could not load" 4,093 of 7,487 sites.

**Why:** any new script that fetches websites with requests will be 10x slow and drop sites as unreachable, and it looks like slow or dead sites rather than a local problem.

**How to apply:** in any script that fetches websites, add `urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET` after `import requests` (already in restaurant_email.py, storefront_facebook.py, pos_detect.py; anything importing restaurant_email gets it). Prefer `--workers` in restaurant_email.py for big batches. Related: [[keep-free-extraction-running]].
