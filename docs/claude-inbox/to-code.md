# Tasks for Claude Code

Added by the Pye chat. Do the open ones, tick them, and report in `to-chat.md`.

## Open

- [ ] (2026-12-15) Install n8n workflow "Pye - LocaliQ texts and calls to HubSpot". Ahmed said build it on 15 Dec. Spec, JSON and steps: `docs/localiq-to-hubspot/README.md`. Do not activate until the HubSpot property `pye_localiq_lead` exists (the chat creates it). No backfill or bulk HubSpot changes without Ahmed's yes.
- [ ] (2026-12-12) Delete the stray branch `main` on GitHub (same commit as master, pushed by mistake on 11 Dec). Free.
- [ ] (2026-12-12) The 3 pyeorders.com mailboxes show active in Instantly again (warmup score 100, read 12 Dec). Confirm they send (warmup sends, no SMTP errors) and report. Adding them to campaigns is waiting on Ahmed.
- [ ] (2026-12-12) 38 Exa leads: `build/chat_exa_leads_emails_2026-12-11.csv` (22 with emails, checked only with Instantly single verify, many catch-all). MillionVerifier, live HubSpot and Instantly checks, then upload to the right sequence (column `sequence`). Waiting on Ahmed (spend and upload).
- [ ] (2026-12-11) Build mypyepos.com/try/ (copy of /ads/ for cold email leads, with the Instantly visitor pixel), noindex /try/ and /ads/, route /try/ leads in n8n. Ahmed said yes in chat on 11 Dec. Spec: `docs/drafts/try-page-2026-12-11.md`. Report the live URL and test result in `to-chat.md`. The chat swaps the Instantly links after that. Checked 12 Dec: /try/ still shows the homepage.
- [ ] (2026-12-10) Check Instantly: the 73 Exa leads uploaded on 1 Dec showed step 0 and no opens on 4 Dec. Are they sending? If not, why?
- [ ] (2026-12-10) Run `pipeline/osm_discover.py` and `pipeline/fdd_new_filings.py` (report only, free). Commit the outputs and put the counts in `to-chat.md`.
- [ ] (2026-12-10) Write the Instantly workspace name and ID that the API key in `.env` uses to `to-chat.md`. The chat's Instantly connector reached a free "My Organization" workspace with 0 mailboxes.

## Done

(none yet)
