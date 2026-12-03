---
name: instantly-pixel-lp
description: "Instantly Website Visitors pixel on lp.mypyepos.com — how it was installed, conflict fix, open items (as of 2026-11-23)"
metadata:
  node_type: memory
  type: project
  originSessionId: fd214275-840b-4f75-b5d7-5a8e875c6ef3
  modified: 2026-11-23T15:39:29.377Z
---

Instantly Website Visitors pixel is live on `lp.mypyepos.com` (the landing page in cold emails). Account allows 1 domain only.

- Installed 2026-11-22 as a new WordPress mu-plugin `instantly-pixel.php` on Jègil's GoDaddy hosting. Nothing else edited; to undo, delete that file.
- First test failed "Pixel conflict" (ZoomInfo, Lusha, LocaliQ via GTM-NRTCNQK). On 2026-11-23 WEBOUM (Jègil's web team) removed GTM, LocaliQ and ZoomInfo from lp.mypyepos.com and mypyepos.com. Instantly tag (`r2.leadsy.ai`) now loads once; Instantly setup shows Test Successful.
- Still loading: HubSpot, Klaviyo, Zendesk, LinkedIn Insight, GA, DoubleClick.

**Open:** visitors not yet confirmed in Lead Finder → Website Visitors; US traffic only (UK/Canada not identified); Jègil's team should confirm removing GTM broke no other tags; reply to WEBOUM and Jègil still pending.

Related: [[keep-free-extraction-running]]
