# Meta ads campaign tracking in HubSpot (17 Dec 2026)

Portal 19497497. Approved by Ahmed on 17 Dec.

## Built

- **Segment "Meta ads leads - Dec 2026"** (list 1174), self-updating:
  utm_campaign = dec_2026_meta_ads.
- **Contact property `meta_lead_stage`** (dropdown, 11 stages): new,
  called_no_answer, connected, demo_booked, demo_done, quote_sent,
  awaiting_documents, trial, won, lost, bad_data.
- **Campaign "Meta Ads Dec 2026"** (object 615623046037), start 8 Dec, audience
  list 1174.
- **Stage filled on all 82 Meta leads** (checked by query): New 14, Called no
  answer 54, Connected 3, Demo booked 8, Demo done 1, Lost 2.
  Rule used: meeting booked > demo_booked; deal at Demo Completed > demo_done;
  lead status Connected > connected; Unqualified > lost; any logged contact >
  called_no_answer; else new.

## Next steps

1. Workflow (web app) to set stage New on each new Meta lead, and move it when
   a meeting is booked or lead status changes.
2. Dashboard "Meta Ads Leads": leads by day, owner, stage, not yet called,
   response time, meetings, deals. Reports drafted first, saved after Ahmed's OK.
3. Daily dashboard email at 8 AM CST to the same two addresses as the SDR
   report. Needs the web app.

Blocker: signing in to HubSpot in Claude's browser forces a 2FA setup (Ahmed's
step), and Google sign-in phone prompts expired 3 times. Ahmed needs to be ready
at his phone before the next try.
