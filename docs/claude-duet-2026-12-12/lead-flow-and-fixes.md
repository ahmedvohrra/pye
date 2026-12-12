# Pye lead flow: where each lead goes and what to fix

Dec 12, 2026

This maps every way a lead reaches Pye, whether it lands in HubSpot, and who is told. It was read from Outlook, Gmail and the Pye repo notes. Nothing was changed in any tool.

## The short version

- Meta ad leads on the /ads/ page work best: they get a welcome email, land in HubSpot with an owner, and one SDR is copied.
- The internal "New Pye ad lead" alert stopped after 10 Dec at 15:30 UTC. Welcome emails still go out, so the automation runs, but the alert with the lead's details no longer reaches Ahmed, Jègil or both SDRs.
- Phone calls from the ads, email replies from Instantly, and future /try/ sign-ups don't reach HubSpot or an SDR on their own.
- Inside HubSpot, call outcomes aren't logged and a departed rep still owns hundreds of records, so reminders and reports can't be trusted yet.

## How each source flows today

| Source | Lands in HubSpot? | Who hears about it |
| --- | --- | --- |
| Meta ad form on /ads/ | Yes, with owner the SDRs in turn | Lead gets a welcome email; Jègil and one SDR are copied. The internal alert stopped on 10 Dec. |
| Same form, via LocaliQ's tracking | No (email only) | Ahmed's Outlook gets a second copy of each form fill |
| Calls to the ad tracking number | No | Ahmed's Outlook only, as a LocaliQ email |
| "Text Us" chat on /ads/ | Unknown | Not seen in mail; needs a check in LocaliQ |
| Main site contact form | Unknown | Routing not confirmed |
| Instantly cold email replies | No, unless someone adds them | Jègil gets each reply; Ahmed gets a daily digest. 6 of 12 interested leads were missing from HubSpot on 8 Dec. |
| Meetings booked on Jègil's HubSpot link | Yes, as a meeting | Slack channel alert only |
| /try/ page (draft, not live) | Yes, once live | No one: the automation has no branch for it yet |
| SDR cold calls | Calls are logged, outcomes mostly aren't | About 492 calls since 20 Nov with no outcome |

## Gaps, in order of impact

1. **Ad lead alert went quiet on 10 Dec.** Around 25 form fills since then reached Ahmed only through LocaliQ copies. SDRs still get the welcome email copy, so leads aren't lost, but nobody gets the lead's details (units, POS, message) in one place.
2. **Ad phone calls go nowhere useful.** A caller who rings the tracking number ends up as an email in Ahmed's inbox, with no HubSpot record and no SDR task.
3. **No call outcomes in HubSpot.** Without outcomes, any automatic reminder will nag about leads already handled and miss the hot ones.
4. **Interested email replies don't become HubSpot leads.** Half the interested replies were missing on 8 Dec, so they fall out of SDR follow-up.
5. **Old owner still on records.** A former rep (deactivated) owns 761 contacts, 346 companies and 250 deals; new contacts tied to the "Pye" company inherit that owner.
6. **Stale do-not-email list.** Instantly is told who to skip from a 9 Oct HubSpot snapshot, so people who enquired since can still get cold emails.
7. **/try/ has no alert.** When it goes live, sign-ups will reach HubSpot but no person.
8. **Smaller items.** Reply drafts still go to Ahmed's personal Gmail rather than the work mailbox; the site shows two different phone numbers; 216 of 258 open deals have had no activity in 90+ days.

## Fixes, in order

| # | Fix | Who |
| --- | --- | --- |
| 1 | Open the trial-form automation, see why the ad lead alert stopped after the 10 Dec edit, and restore it. Test to Ahmed's work mailbox first. | Claude Code session with server access, with Ahmed's yes |
| 2 | Have LocaliQ calls and texts create a HubSpot contact and a call-back task for the SDR on turn, or at least forward to both SDRs. | Ahmed asks LocaliQ; Claude Code builds the HubSpot step |
| 3 | Make logging a call outcome part of every call, using HubSpot's required call outcome setting. | Jègil sets it; the SDRs follow it |
| 4 | When an Instantly reply is marked interested, create or update the HubSpot contact, assign the SDR on turn, and add a task due the same day. | Claude Code session, with Ahmed's yes |
| 5 | Move the former rep's records to Jègil or split between SDRs, and fix the "Pye" company owner so new contacts stop inheriting that owner. | Jègil in HubSpot |
| 6 | Refresh the HubSpot do-not-email list into Instantly before every upload, and weekly. | Claude Code session |
| 7 | Add the /try/ branch to the automation before the page goes live. | Claude Code session |
| 8 | Then add SDR reminders: new lead not called in 15 minutes, interested reply with no task, meeting booked with no prep note, deal idle 14 days. | Jègil in HubSpot workflows, once 3 is in place |
| 9 | Pick one site phone number and one reply-draft mailbox. | Ahmed |

## Still to check

- Whether HubSpot has every ad lead since 10 Dec with an owner. Notes from 12 Dec morning count 27 since 9 Dec, which suggests yes.
- Where the "Text Us" chat and the main site contact form send leads.
- Whether Facebook's own in-app lead forms are in use; that needs Meta Ads Manager.
