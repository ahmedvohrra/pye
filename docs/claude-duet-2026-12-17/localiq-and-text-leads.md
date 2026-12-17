# LocaliQ leads: backup routine and text replies (15 to 17 Dec 2026)

## Where LocaliQ leads come from

LocaliQ mails Jègil's mailbox (copies reach Ahmed's
work Outlook). Kinds of mail:

- "You have a new SMS message": a text from the "Text Us" widget on the /ads/
  page. One mail per message. LocaliQ's AI already auto-replies to these.
- "Call from ... (New)": a tracked call, no transcript.
- "Form Submission via Social (New)" / "via Direct Site Traffic (New)": the same
  form fills the site integration already sends to HubSpot.

Nothing synced LocaliQ texts or calls into HubSpot before this work.

## The n8n build (15 Dec)

- An n8n workflow plus parser and tests is on GitHub branch
  `claude/project-thread-oj7cyt`, folder `docs/localiq-to-hubspot/` (not on
  master). It reads new LocaliQ SMS and call mails, finds the contact by the
  last 10 phone digits, adds a note, or creates the contact, alternates the
  owner between Wilson and Karl, and adds a call task if none is open.
- Contact property `pye_localiq_lead` (Text / Call / Form) was created in
  HubSpot on 16 Dec.
- n8n runs on Ahmed's laptop, so the install waits until he has it again.
- Don't set `utm_source=localiq` on new contacts: an old 2025 nurture workflow
  enrolls on it.

## Backup routine "LocaliQ lead backup check" (live since 16 Dec)

A Claude Duet routine on the new account (routine id
`trig_01E6Wc8oymXGd4aFSdHepT2x`), every 2 hours at :46.

1. Reads LocaliQ lead mails from the last 2.5 hours.
2. Skips junk (password-reset spam, wrong numbers).
3. Looks each lead up in HubSpot by phone (with and without +1) and email.
4. If missing: creates the contact (+1 phone, lead status New), gives it to the
   SDR who did not get the last one, adds a "Call new LocaliQ lead" task due
   within 1 hour and a note with the message.
5. Emails Ahmed's Gmail only when it added a lead. Never emails a lead.

It ends on 23 Dec 2026, or when Ahmed says n8n is back, or after 3 failed runs
in a row.

**Open:** every 2 hours cannot meet the 30-minute rule. Options: run it every
15 minutes, or move n8n to an always-on server. Waiting on Ahmed's yes.

## AI replies to texts

- LocaliQ already replies with AI. Their rep said on 15 Dec that Pye only pays
  for a tracking number and URL, "not a lead flow system".
- LocaliQ's paid "Convert" plan includes an AI SMS agent; CRM integration is
  only on their Custom plan.
- Ahmed asked the LocaliQ rep on 16 Dec whether the current AI answers and the
  after-hours message can be edited, and what it costs. No reply as of 16 Dec
  21:00 UTC.
- Backup option if LocaliQ can't: Quo (formerly OpenPhone) with its Sona AI
  agent and a new text number on the page (the call tracking number stays with
  LocaliQ). Twilio + n8n is the last option. Nothing bought.
