# HubSpot SDR automations (built 16 to 17 Dec 2026)

Portal 19497497 (PYE Pos), Sales Hub Professional. SDRs: Wilson and Karl.
All four workflows below are ON. Built in the HubSpot web app; the HubSpot
connector cannot list or edit workflows.

**How to turn any of them off:** HubSpot > Automations > Workflows > open the
workflow > Turn off. Turning off stops new enrollments; tasks already made stay.

| Workflow | ID | What it does |
|---|---|---|
| SDR follow-up: active lead with no next call (7-call chain) | 1953441204 | New leads (created in the last 30 days) owned by Wilson or Karl, lead status New / Open / In progress / Attempted / Connected, with no next activity. Makes 7 call tasks for the owner, 4 days apart (day 0, 4, 8 ... 24). Stops when lead status leaves the active list or a meeting is booked. |
| 3-call follow-up for older leads | 1954195221 | Older leads get 3 call tasks. A start date (contact property `old_lead_call_start_date`) was set on 359 leads, 10 per SDR per weekday, newest first, so the load is spread. Wilson's list ends about 31 Dec, Karl's about 26 Jan. |
| Speed-to-lead ping | 1954200415 | In-app notification to the contact owner when a lead is created (less than 1 day old). Existing contacts were not enrolled. |
| Stale deal alert | 1953558165 | Open deal with no activity for 7 days: task to the deal owner asking for a comment on where the deal stands. If still nothing after 3 more business days (10+ days), in-app ping to Ahmed. Re-enrolls on Last activity date. Existing deals not enrolled at turn-on. |
| No-show demo: rebook task for SDR | 1954201870 | When a meeting outcome is set to No-show on a Wilson- or Karl-owned contact, a rebook task goes to the SDR. Event-based, so only future no-shows. |
| Meta ad leads: call task for owner (from 15 Dec) | 1952478260 | Unchanged except the time window (below). |

## 30-minute call rule (live 17 Dec)

Jègil's rule, passed on by Ahmed: call every new lead within 30 minutes; a lead
that comes in after hours gets called first thing the next business day.

- Calling hours: Alabama working hours, set as **Mon to Fri, 8 AM to 5 PM
  Central**.
- Workflow 1953441204 step 1 and workflow 1952478260 now make the call task
  due **Immediately**, and both only run actions inside that window. A lead
  that arrives at night gets its task at 8 AM the next business day.
- The speed-to-lead ping is instant.
- Not built yet: a 30-minute check that pings Ahmed if the lead is still not
  contacted.

## Dashboard "SDR Lead Follow-up" (25337714)

- New table added 17 Dec: **"Engaged leads gone quiet (7+ days)"**: Wilson and
  Karl's leads at In progress / Open Deal / Connected with no activity for over
  7 days.
- A by-SDR chart was skipped because "SDR leads by lead status" already shows it.
- The daily dashboard email (8 AM CST, PDF) now goes to two addresses: Ahmed's
  Gmail and his work address.
- Data gap: only about 5 of roughly 700 SDR leads since 17 Sep are marked
  Connected, so lead status is not being kept up.

## One-off work in HubSpot (16 Dec)

- 127 call tasks made: 14 for Meta leads never called, 113 for "attempted to
  contact" leads with no next step (spread over 16 to 22 Dec).
- Ahmed's work address added as a free View-Only HubSpot user.
- Jègil's deals: 17 live deals got a "Deal update: add a comment" task (due
  17 Dec). 32 old deals moved to Closed lost (reason "Cold/possible future
  opportunity", note "Inactive: no activity since before Sep 2026"). 3
  onboarding deals moved to Suspended. A restore list (deal, old stage) is kept
  in the project files, not in this public repo.
- Closed lost already requires "Closed Loss Reason" in the Sales Pipeline. No
  change made. The other 6 pipelines were not checked.

## Limits found

- A HubSpot workflow cannot loop back to an earlier step, and re-enrollment
  cannot use the owner / status / next-activity filters. That is why the
  follow-up is a straight chain of 7 tasks, not a loop. Downside: a new task is
  made even if the last one is still open.
- A daily cap (e.g. 50 activities per SDR) is not possible on Sales Hub Pro
  without custom code. The start-date spread is used instead.
- Enrolling contacts in a sequence from a workflow needs Sales Enterprise.
  Webhook triggers and custom code need Data Hub Pro.
- The HubSpot connector cannot read calls, tasks or meetings until an admin
  turns on Settings > AI > "Customer conversation data".
- The connector has no contact merge. Merges are done in the web app.

## Still open

- 116 unowned leads from the 18 Nov SDR call-list upload (made by our own
  `pipeline/hubspot_add_call_list.py`, not an Instantly sync): 17 had calls,
  99 untouched. Split between the SDRs: Ahmed said "later".
- One unowned Facebook form lead from 14 Dec: give
  it an owner? Waiting on yes.
- Booking alert: a lead who books on Jègil's HubSpot meeting link gets no task
  or ping for the SDR who owns them (one booked lead fell through this way on
  16 Dec). Proposed workflow: meeting booked on that link > call task + ping to
  the owning SDR, or a team / round-robin meeting link with the SDRs. Jègil
  wants the SDRs to be able to take discovery calls. Waiting on yes.
- Sequence: 4 manual email drafts written (60-day trial copy), not built.
  "No setup fee" in a draft is unverified; drop it unless confirmed.
