---
name: hubspot-no-action-mail
description: "Ahmed 8 Dec 2026 - a HubSpot contact with no action (stage lead/blank, no deal) is mailed now; no 6-month wait"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2309b1cc-3e4b-4e20-8f67-8f5f1634eee2
  modified: 2026-12-07T19:10:18.429Z
---

A lead already in Jègil's HubSpot with no action on it (stage lead, subscriber or blank, and no deal) goes in. Do not drop it for being in HubSpot or for recent "activity". Only SQL, opportunity, customer or a deal still blocks.

**Why:** Ahmed, 2026-12-08: those HubSpot leads aren't being worked, so holding them loses leads. Replaces the 6-month part of the 2026-11-05 quiet rule.

**How to apply:** treat lead-stage, no-deal HubSpot hits as sendable in any prep. `quiet()` in `pipeline/hubspot_age.py` still has QUIET_DAYS (6 months), and CLAUDE.md still says 6 months; change those only with Ahmed's yes, since it affects every rebuild.
