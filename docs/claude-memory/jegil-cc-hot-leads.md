---
name: jegil-cc-hot-leads
description: Jègil goes in CC on every hot-lead alert and every HubSpot addition (Ahmed 10 Dec); test runs to our own inbox first
metadata:
  node_type: memory
  type: feedback
  originSessionId: fd214275-840b-4f75-b5d7-5a8e875c6ef3
  modified: 2026-12-10T13:59:52.327Z
---

Ahmed, 2026-12-10: "keep jegil in cc for all hot leads and for all hubspot additons for visibility". Then: "lets do test runs first".

Hot lead = clear kiosk intent (filing that requires kiosks, interested reply, ad form, news of adding kiosks). It goes to the next SDR in turn (Wilson/Karl alternate, same turn as the n8n ad-lead auto-send) with Jègil in CC. Every contact we add to Jègil's HubSpot also reaches him (CC on the alert or the batch notice).

**Flow since 10 Dec ("Yes, switch", replacing "alert to Ahmed, he forwards to the SDR"):** hot leads are rare (1 to 3 a week), so we email the lead first ourselves.
- Interested reply in Instantly: answer in the same thread through `pipeline/send_followups.py`, words Ahmed approved in chat, SDR in turn + Jègil in CC.
- New hot lead with no thread (e.g. Braden Turner): Claude creates a DRAFT in Ahmed's Outlook (ahmed.vohra@mypyepos.com), To the lead, CC the SDR + jegil@mypyepos.com. Ahmed edits and presses send. Claude never sends it.
- Plus a separate short context email to the SDR (signal, LinkedIn, who is next, HubSpot task), Jègil in CC, also a draft Ahmed sends.
- When the lead replies, the SDR replies to all and owns the thread (US hours, Ahmed asleep).
Nothing reaches a lead, the SDR or Jègil without Ahmed pressing send.

**Why:** Ahmed wants Jègil to see the work as it happens, not only in weekly reports, and wants to own the copy the SDR uses.

**How to apply:** This is Ahmed's standing OK to CC Jègil on these internal alerts. It does not relax [[send-only-on-explicit-yes]]: each new alert template needs Ahmed's yes on the exact text, and every new flow gets a test run to our own inbox (ahmed.vohra@mypyepos.com) before it goes live. Never email leads from this flow. Related: [[reports-to-mypyepos]], [[show-data-not-advice]].
