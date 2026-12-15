# Work from 13 to 15 Dec 2026 (Claude Duet, before account switch)

Handoff written 15 Dec 2026, about 18:10 UTC, because Ahmed is moving to a new Claude account.
Pending items are in [docs/TODO.md](../TODO.md) under "Latest session: 15 Dec 2026".

Leads' phone numbers and emails are left out; look leads up in HubSpot by name or record ID.
"The two SDRs" means Wilson and Karl, who own the Meta ad leads. HubSpot portal 19497497.

| File | What it is |
|---|---|
| `README.md` | This handoff: what was built, where it lives, decisions, rules. |
| `workflows.md` | Every HubSpot workflow (56), which are ON, what Claude built, clash check, gaps. |

## What was built (all in HubSpot unless noted)

- **Workflow "Meta ad leads: call task for owner"** (ON since 15 Dec). New contacts whose utm_campaign contains `meta_ads` get a call task for their contact owner. It does not change owners. Only contacts created from 15 Dec on; the 66 older Meta leads were not enrolled. Checked against all 56 workflows: no clash.
- **Owners are already set by the site integration** when a Meta lead is created, alternating the two SDRs. No HubSpot workflow assigns owners. (Lesson: check what exists before building.)
- **Dashboard "SDR Lead Follow-up"**: 6 reports. Meta leads with no logged call; with no next task; leads by SDR; SDR leads by lead status; open sales deals by stage and owner; calls logged by SDR in the last 7 days.
- **Dashboard email "SDR follow-up daily (Ahmed)"**: daily 8 AM CST (7 PM PKT), to Ahmed only, with a PDF of the dashboard. HubSpot cannot put charts in the email body, only a link and an attachment.
- **Demo daily emails** sent to Ahmed only: a "pretty" version, then a one-table version (rows: Meta leads, new since 14 Dec, never contacted, no next task, calls in 7 days, calls with outcome, open deals; columns: each SDR and total). A daily send of this one-table email is not set up; it waits on Ahmed's OK and needs a scheduled task.
- **Record cleanup (14 Dec)**: Tiger Foods deal closed lost (no response), stale tasks closed; Mr. Gyro's quote and calls logged on the deal; Kettle calls linked to the contact and a Kettle deal created; owners set on two unowned interested leads; Falafel City and Baskin-Robbins contacts added; 49 follow-up tasks created.
- **Product prices**: prices were already saved on products in HubSpot. Only change: "Software License Fee - SaaS" was blank, now $89/month (product 48530217630). Other common prices: Eclair subscription $289.45/mo, 2nd kiosk license $39, shipping $250.
- **Deal "Iram martinez - Food Truck"** (69882021508, Sales Pipeline, Demo Completed, owner Wilson) with 7 line items from Jègil's email. The connector cannot create quotes: someone clicks Create quote on the deal, picks the usual template and adds the 4-payment note.
- **Fathom (free plan)** on Ahmed's account: auto-record on, HubSpot connected (summary and tasks after calls with outside contacts), auto-share to attendees set to nothing, consent emails off (the in-meeting banner stays). Zoom fully connected.
- **One-page sales pipeline deck** (3 slides): https://claude.ai/artifact/PvtHsK4Fcrir7osvH2kVhK (private to the old account).
- **Pye intent signals** Claude Doc (options: Datalane, FullEnrich, PredictLeads, Apify actors): https://claude.ai/artifact/XSGmPCcQ6XeESdq36sZ31u (private to the old account).

## Key HubSpot IDs

| What | ID |
|---|---|
| Workflow "Meta ad leads: call task for owner" | 1952478260 |
| Dashboard "SDR Lead Follow-up" | 25337714 |
| Test contact "TEST Demo Meta Lead (delete me)" | 270401378966 |
| Iram martinez - Food Truck deal (Wilson) | 69882021508 |
| Tiger Foods deal (closed lost, No Response) | 67368407674 |
| Mr. Gyro's deal (Rodrigo) / note | 69263745298 / 123489898664 |
| Kettle deal (Wilson) / contact Ciaran / note | 69700621429 / 264210023573 / 123490091370 |
| Starvin Marvins (owner Karl) | 228941819284 |
| Malelani (owner Wilson) | 228974857004 |
| Falafel City (Karl) | 270284582514 |
| Baskin-Robbins, Dana Rakvica (Wilson) | 270284705293 |

## Findings that matter

- **Zoom Phone duplicates**: Zoom Phone creates "Auto Zoom Phone" contacts instead of logging calls on the lead. Cause: many lead phones are saved without `+1` (10 digits or formatted). HubSpot has no setting for this; the "create contact" option is in Zoom's own admin (Nick and Jègil manage it). Lasting fix: the site integration saves numbers with `+1`. About 90 extra Zoom contacts exist; none merged or deleted. A backup of the current Meta lead phones was saved on the old account before any change.
- **Fathom limits**: logs to HubSpot only on calls with an outside contact; free plan covers up to 3 users per domain; detailed AI summaries for 5 calls a month, basic after that. It only records calls its owner is actually on. Demos run in Jègil's Zoom room, so recording every demo needs Jègil's own free Fathom.
- **HubSpot Notetaker** was dropped: Sales Pro seats only, capped later. Moving Angela's Sales Pro seat to Jègil was held, nothing changed. Sales Pro: Juan, Wilson, Karl, Rodrigo, Angela. Core: Ahmed, Jègil, Nick, Ana, Gurbachan, Ascendit user.
- **Calls are logged without outcomes**: in the last 7 days, 371 calls logged (Karl 274, Wilson 97), none with an outcome. Open deals total $50,733, most without an amount; Wilson owns 2 open Sales deals, Karl 0. Lead status is blank on most Meta leads.
- **Text-only ad leads**: LocaliQ text and call leads only arrive as Outlook emails. 6 people who texted between 11 and 14 Dec are not in HubSpot: Billy Coston, Jose Santana, Kevin (262 area code, not the Kevin form record), Omat, Rj, Charissa Thai. What each asked is in the LocaliQ text emails in Ahmed's Outlook.
- **Instantly**: replies have no "Interested" sync into HubSpot.
- **HubSpot billing**: an alternate renewal quote expires 26 Dec (effective 27 Dec, drops Marketing Hub). The quote page is blocked by a past-due invoice. Nothing changed.

## Ahmed's rules (keep following these)

- Very short, simple messages.
- Nothing goes to Jègil, the SDRs or anyone without his approval.
- Messages for Jègil share facts only, no asks or instructions to him.
- No step-by-step how-to rules for SDRs (micromanagement). The SDR sheet is only for visibility; SDRs work and log in HubSpot.
- Check what already exists before building anything.
- Use a 60-day trial in all copy, not 90.
- Assigning HubSpot contacts to the SDR whose list they are on needs no question.
- Never spend money without asking. Never email a lead on your own.

## Scheduled jobs on the old account (they stop with it)

- Fathom demo check (hourly, read only, stops itself after the first demo report).
- Weekly restaurant openings (Mondays 9:33 AM PKT).
- Pye daily news leads (10:37 AM PKT).
- Morning brief and check-ins.
- Watch for /try/ link swap (already switched off).

Recreate any of these on the new account if still wanted.
