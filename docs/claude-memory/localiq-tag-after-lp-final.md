---
name: localiq-tag-after-lp-final
description: "Remind Ahmed to add Jègil's LocaliQ tag once the landing page is finalized; it conflicted with the Instantly pixel before"
metadata:
  node_type: memory
  type: project
  originSessionId: 8fb74a5c-c66c-4ba9-b8f5-3de9346ec778
  modified: 2026-12-02T11:01:35.176Z
---

On 2026-12-02 Jègil asked to add a LocaliQ tag (cdn.rlets.com/capture_configs/00f/0a5/ad1/b1f4d9c855ab0e22ede5899.js) to the global header of mypyepos.com and its subdomains. Ahmed parked it: "remind me once we finalize landing page". Full entry in docs/TODO.md.

**Why:** LocaliQ is the tag WEBOUM removed on 2026-11-23 because it caused the Instantly "Pixel conflict" on lp.mypyepos.com ([[instantly-pixel-lp]]).

**How to apply:** As soon as the landing page drafts (site-drafts C3/C4) are finalized, remind Ahmed. Recommend mypyepos.com only, or add to both and rerun the Instantly pixel test.
