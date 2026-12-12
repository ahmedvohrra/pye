# Pye HubSpot cleanup and SDR reminders

Dec 12, 2026

The biggest gap is that SDR calls leave no trace in HubSpot, so no reminder can fire. Fix call logging first, then switch on five reminder workflows for the SDRs. Nothing in HubSpot has been changed.

## Record gaps

The counts below come from a read-only HubSpot audit on 8 Dec, plus changes made 10 to 12 Dec. Chrome was not connected today, so they need one live re-count before any cleanup.

| Gap | Size (8 Dec unless noted) | Cleanup | Who |
| --- | --- | --- | --- |
| Calls with no outcome | About 492 SDR calls since 20 Nov. On 11 Dec both SDRs left the "logged in HubSpot" box unticked in their daily reports | Make Call outcome required when a call is logged, and log calls in HubSpot, not only in the sheet | Jègil (setting), the SDRs |
| Deactivated owner | A former rep, now deactivated, owns 761 contacts, 346 companies and 250 deals (27 open). New contacts pick that owner up through company owner sync | Reassign those records to the SDRs in one bulk edit, then turn off owner sync from company to contact | Jègil names who takes them; an admin moves the 346 companies |
| No owner | 49,128 contacts | Leave cold imports unowned. Give an owner only to contacts with activity in the last 90 days or an open deal | Script after your yes |
| Lifecycle and lead status | 99,612 contacts (97%) at Lead; 100,009 with no lead status. Interested leads Malelani and Starvin Marvins still at Lead with no owner | Set lead status from the call outcome (workflow 6 below). Move anyone who replied with interest to SQL | Workflow, then script |
| Interested replies missing from HubSpot | 6 of the 12 leads Instantly marked interested | Instantly to HubSpot sync for "interested" status (workflow 1 below) | Ahmed |
| Contacts with no email | 46,376, so HubSpot cannot merge their duplicates | Dedupe by phone and company name before the SDR list grows | Script after your yes |
| Junk company names | "business.site" 32, "mysite" 18, "weebly" 11 | Rename from the website domain or delete if empty | Script after your yes |
| Test leads | At least 9 test submissions from the ads page (8 to 10 Dec), such as "TEST" and "Ahmed welcome check" 1 to 4 | Delete them so they stop counting as Meta leads | Ahmed |
| Stale deals | 216 of 258 open deals had no activity for 90+ days; 253 were past their close date | Close as lost with reason "No response", or move to a Nurture stage | Jègil decides |
| Sales fields | POS filled on 5,798 contacts, number of locations on 449 | Fill from our lead sheets where the email matches | Script after your yes |

## Where follow-ups slip, and the reminder for each

Follow-ups slip in six places. On 11 Dec both SDRs reported 0 follow-up calls and 0 follow-up emails, after 51 voicemails between them, and positive conversations had no next step listed. Each row is one HubSpot workflow that creates a task for the contact owner, so the reminder lands in the SDR's task list and HubSpot notifies them.

| # | Where it slips | Trigger (enrollment) | What the workflow does |
| --- | --- | --- | --- |
| 1 | Meta ad leads wait. Some ad leads were untouched after 2 days | Contact created with utm\_campaign = dec\_2026\_meta\_ads (later any paid\_social source) and Contact owner is known | High-priority Call task, due now. After a 10-minute delay, if no call is logged (Last contacted is unknown), email the owner and Jègil |
| 2 | Interested email replies never reach HubSpot (6 of 12) | Instantly lead status changes to Interested (Instantly automation, or n8n webhook) | Create or update the contact, set owner the SDRs in turn, Lead status = Open, and a high-priority Call task due in 1 hour |
| 3 | Voicemails and no-answers get no second try | A call is logged with Call outcome = Left voicemail or No answer (re-enrollment on) | Call task due in 2 business days. On the 3rd attempt with no answer, an Email task instead and Lead status = Attempted to contact |
| 4 | Positive calls with no booked next step | A call is logged with Call outcome = Connected and Lead status set to Interested | Task "Book demo on Jègil's link" due next business day, and a note to Jègil |
| 5 | Meetings are not confirmed or followed up (several booked for mid to late Dec) | Meeting outcome = Scheduled | Task "Confirm meeting" 1 day before the start time, and task "Log meeting outcome" 1 day after |
| 6 | Warm leads go quiet, and open deals go stale | Lead status is In progress or Interested, and Last activity date is more than 7 days ago. For deals: deal open and Last activity date more than 14 days ago, or close date in the past | Follow-up task for the owner; for deals, task "Update stage or close date" |

These need HubSpot workflows, which come with Professional plans. The 7 deal pipelines suggest a Professional plan, but that is not confirmed. If workflows are not available, rows 1 to 3 can run from n8n instead, because our key can create tasks (proven on 10 Dec).

## Order of work

Call logging comes first, because workflows 3, 4 and 6 only fire when a call is logged with an outcome.

1. Make Call outcome required in HubSpot call settings, and tell the SDRs to log every call there (Jègil).
2. Switch on workflow 1 (Meta leads) and workflow 3 (voicemail retries). They cover the most volume.
3. Add workflow 2 (Instantly interested to HubSpot) in n8n.
4. Switch on workflows 4, 5 and 6.
5. Reassign the former rep's records once Jègil names the new owner, delete the test leads, and close or nurture the stale deals.
6. Build a Monday check that counts calls with no outcome, contacts with no owner and overdue tasks, and sends the numbers to you and Jègil.

Each workflow, script and bulk edit is a separate change in HubSpot and waits on your yes.

## Open questions

- Who takes over the former rep's records: one of the SDRs or Jègil?
- Does the HubSpot plan include workflows (Professional or higher)?
- Who gets interested leads with no owner: alternate between the SDRs, or by state?

## Sources

- Read-only HubSpot audit, 8 Dec (Pye repo chats), and the repo notes in docs/TODO.md and docs/HANDOFF-2026-12-12.md.
- The SDRs' daily reports for 11 Dec, in Outlook.
- "New Pye ad lead" alerts, 6 to 10 Dec, in Gmail.
- [HubSpot: sync ownership between contacts and companies](https://knowledge.hubspot.com/object-settings/sync-ownership-between-contacts-and-companies)
- [HubSpot: create tasks](https://knowledge.hubspot.com/tasks/create-tasks)
- [HubSpot: use lifecycle stages](https://knowledge.hubspot.com/records/use-lifecycle-stages)
