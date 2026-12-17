# Work from 16 to 17 Dec 2026 (Claude Duet, new account)

Handoff written 17 Dec 2026, about 07:45 UTC, updated about 11:15 UTC. Follows
[claude-duet-2026-12-15](../claude-duet-2026-12-15/README.md).
Pending items are in [docs/TODO.md](../TODO.md) under "Latest session: 17 Dec 2026".

Lead names, phone numbers and amounts are left out of this public folder. Look
leads up in HubSpot. SDRs: Wilson and Karl. HubSpot portal 19497497.

| File | What it is |
|---|---|
| [hubspot-sdr-automations.md](hubspot-sdr-automations.md) | The 5 new HubSpot workflows (7-call and 3-call follow-ups, speed-to-lead ping, stale deal alert, no-show rebook), the 30-minute call rule, the gone-quiet dashboard table, how to turn each off, limits, open items. |
| [localiq-and-text-leads.md](localiq-and-text-leads.md) | LocaliQ lead mails, the n8n build, the 2-hour backup routine, AI replies to texts. |
| [zoom-fathom-findings.md](zoom-fathom-findings.md) | Why Zoom Phone makes duplicate contacts, the +1 test, why Fathom has recorded nothing yet. |
| [meta-campaign-tracking.md](meta-campaign-tracking.md) | Meta Ads Dec 2026 campaign, self-updating Meta lead list, 11-stage Meta lead field, 82 leads staged; dashboard and daily email next. |
| [shift4-loyalty-customer-data.md](shift4-loyalty-customer-data.md) | How kiosk customer data could reach Shift4 / SkyTab loyalty: "Save Customers" setting, memberGuid, CSV fallback. |

## Other findings

- **/try/ landing page** is live on the main site at mypyepos.com/try/ (checked
  16 Dec): 60-day copy, kiosk demo, form, FAQ all render. The HubSpot draft
  (19497497.hs-sites.com/try) is not what's live. The page files are unchanged
  since 12 Dec and are in
  [claude-duet-2026-12-12/try-page](../claude-duet-2026-12-12/try-page/).
  Still open: add the page in Instantly (Ahmed doing it), the Instantly visitor
  pixel, the n8n branch for /try/ form posts.
- **SDR research**: unchanged since 12 Dec, in
  [claude-duet-2026-12-12/sdr-research](../claude-duet-2026-12-12/sdr-research/).
  The SDR plan still has no single monthly price from Jègil (searched mail on
  16 Dec). The only price list since then is one food-truck quote.
- **Instantly to HubSpot**: nothing syncs today. Instantly's own automations can
  do it (0.25 credits a run, no backfill, built in the Instantly builder with a
  HubSpot sign-in). Plan offered: positive reply > create or update contact >
  note > task. Owner for these: Ahmed (HubSpot owner "ahmed vohra"). 3 of the 10
  "interested" Instantly leads are not in HubSpot. Needs Ahmed's laptop.
- **Ahmed's work inbox**: since a GoDaddy forward was added on 10 Dec it got
  about 200 mails a day. Two Outlook rules made 16 Dec ("Claude: Loan offers to
  Archive", "Claude: Promos to Archive") with categories. Real LinkedIn messages
  and supplier mail can land in Archive under Promos. Root fix: forward only
  LocaliQ, HubSpot and GoDaddy mail.
- **HubSpot workflows study guide** (Claude Doc, new account):
  https://claude.ai/artifact/CCknLjRBREbRHAnvj6EShr

## Scheduled jobs on the new account

- "LocaliQ lead backup check", every 2 hours, ends 23 Dec (see
  localiq-and-text-leads.md).
- Weekly Pye update for Jègil, Mondays 6 PM PKT.
- Morning brief and check-ins.
