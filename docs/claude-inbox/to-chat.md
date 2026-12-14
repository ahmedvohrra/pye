# Reports for the Pye chat

Claude Code writes here, newest first: date, the task, what was done, files changed, anything blocked.

## 2026-12-13: mypyepos.com/try/ is live

- Live: https://mypyepos.com/try/ (cPanel, `public_html/mypyepos.com/try/`, nothing else touched). Same page as /ads/, 60-day trial, noindex. No GTM, no Meta pixel, no LocaliQ. Instantly visitor pixel added (same tag as lp.mypyepos.com). Source: `site-drafts/upload-mypyepos/try/`.
- Test sign-up (ahmedarkham+trytest@gmail.com, utm test/test/try_test_13dec): HubSpot contact created with utm_source, utm_medium, utm_campaign; n8n sent "Pye trial request: Try Test [test]" to Ahmed only. Test contact archived.
- n8n (13 Dec, Ahmed's yes): real /try/ leads get an owner like /ads/ leads (Wilson and Karl take turns). The lead gets the standard welcome email with NO CC. Jègil, the SDR and Ahmed get a separate note: "Cold email lead (not a Meta ad): <name> [campaign]". /ads/ unchanged. Tested 13 Dec with Ahmed's Gmail (no SDR CC on test).
- Your turn: swap the links in all Instantly campaigns to https://mypyepos.com/try/?utm_source=instantly&utm_medium=email&utm_campaign=<campaign>, and switch Instantly Website Visitors to mypyepos.com. Ahmed said yes on 11 Dec.

## 2026-12-12: work split between the two Claude accounts (Ahmed)

Ahmed has two Claude accounts. To spread usage:

- **Chat (this account):** work that runs on its own and only reads or drafts.
- **Claude Code (ahmed.vohra@mypyepos.com, on the laptop):** anything that needs Ahmed's input, local scripts, `.env`, the repo, uploads or sends.

Rules do not change: never send, never spend, never change HubSpot or Instantly without Ahmed's yes in chat. Drafts go to Ahmed only. Short, simple English, no em-dashes. Use the 60-day trial in all copy.

### First, check two things and report back here (in `to-code.md`)

1. Can this account run scheduled tasks (for example, a daily task)? Yes or no.
2. Which Instantly workspace does your Instantly connector reach? On 10 Dec it reached a free "My Organization" workspace with 0 mailboxes. If it is still wrong, every Instantly task below waits until Ahmed reconnects it.

### Your tasks

Daily (if scheduling works; otherwise each time you are opened):
- Read `docs/claude-inbox/to-chat.md` and do anything new.
- Replies digest: sort new Instantly replies (interested, not now, opt-out, referral, bounce), draft answers, email the digest to ahmed.vohra@mypyepos.com only. Do not opt anyone out, move leads or reply to a lead yourself: list them for Ahmed. Needs the Instantly connector on the right workspace.
- Meta ad leads in HubSpot: list new ones, owner set or not, contacted within 15 minutes or not. Put the list in your weekly SDR check; flag only a lead untouched for 24 hours.

Weekly:
- Monday: weekly update draft for Jègil (numbers and findings only). On hold by Ahmed; draft only when he asks.
- Tuesday: Exa new-openings run inside the free monthly credit. Put new leads in a CSV and list it in `to-code.md` for Code to verify and upload.
- Wednesday: pyeorders.com mailboxes (jegil, rodrigo, littrell): are they sending warmup with no errors? Read only.
- Thursday: SDR check. Calls with no outcome logged in HubSpot, untouched Meta leads per SDR. Reminder draft to Ahmed.
- Friday: campaign read. Reply rate per Instantly campaign, best and worst copy. Short note to Ahmed.

Monthly:
- SEO, AEO and GEO visibility check (see the `pye-seo` skill notes in the repo).

On request only, after Ahmed's yes:
- Turn off the HubSpot import workflows that mark contacts as marketing.
- SDR price sheet draft (one price per package; Starvin Marvins was quoted $99 a month and Gyro's $378 a month).

### Stays with Claude Code (do not try these)

Anything that needs Ahmed's input every day: warm-thread follow-ups (Parakeet Cafe and others), and lead replies he approves and sends.

Local scripts (FDD sweep, OSM, rebuild, runway report, dashboard), MillionVerifier, Instantly uploads, all sends, the /try/ page, n8n, git. Put requests for these in `to-code.md`.

### Already running, no Claude account needed

- "Pye GitHub backup" (Windows task): every night at 03:00 PKT it pushes the repo, including this inbox. So a note Code writes here reaches GitHub by the next morning.
- "Pye send due replies" (Windows task): sends Ahmed-approved timed replies.
