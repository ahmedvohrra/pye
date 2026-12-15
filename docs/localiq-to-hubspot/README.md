# LocaliQ texts and calls into HubSpot (n8n)

Asked by Jègil on 15 Dec 2026: texts to the LocaliQ ad number need tracking.
Ahmed chose n8n plus HubSpot, $0. Built here; the laptop session installs it.

## What it does

Every 5 minutes n8n reads new mail from `software@localiq.com` in Ahmed's
Outlook (LocaliQ already sends every text, call and form there). For each:

1. **Parse** (`parse.js`): kind (Text, Call, Form), name, phone, message, time.
   Skips the daily report and copies of the website `/ads/` form (those already
   reach HubSpot through "Pye - LP trial form").
2. **Find** the contact by the last 10 digits of the phone
   (`hs_searchable_calculated_phone_number` / `_mobile_number`, checked live:
   9806776119 finds James Hemingway). Zoom Phone junk contacts are ignored.
3. **Owner** (`pick_owner.js`): keep the existing owner. A new or unowned lead
   gets the next SDR in turn: Wilson (100156885), Karl (100156856).
4. **Save**: create the contact (+1 phone, name, lead) or update it. Tick the
   new property `pye_localiq_lead` (Text / Call / Form).
5. **Note** on the contact with the message and time.
6. **Call task** for the owner, high priority, due now, but only when the
   contact has no open task. LocaliQ's AI sends one email per message, so a
   chatty lead gets notes, not ten tasks.

Nothing emails or texts anyone. It only writes to HubSpot.

## Before it goes live

- [ ] HubSpot property `pye_localiq_lead` ("LocaliQ lead", checkboxes: Text,
      Call, Form) exists. The Pye chat creates it after Ahmed's yes. Without
      it, the Save step fails with HTTP 400.
- [ ] Do not put `localiq` in `utm_source`: the old "LocaliQ Leads" list (390)
      feeds the 2025 nurture workflow 1646082392, which sends emails.

## Install (laptop Claude Code, with `N8N_BASE_URL` / `N8N_API_KEY` in `.env`)

1. `python3 docs/localiq-to-hubspot/build_workflow.py` then import
   `localiq-to-hubspot.n8n.json` with `POST /api/v1/workflows` (inactive).
2. HubSpot credential: reuse the one "Pye - LP trial form" (`vRKLQVftXgakvNaw`)
   uses. It needs contacts read/write; check notes and tasks scopes too.
3. Round robin: read how "Pick SDR" in `vRKLQVftXgakvNaw` keeps its turn. If it
   can be shared (same store), use it so web and LocaliQ leads alternate
   together. Otherwise keep the workflow's own static counter.
4. Outlook credential (Microsoft OAuth2, `Mail.Read`) for
   ahmed.vohra@mypyepos.com. n8n is on HTTPS now, so the Azure redirect URL
   works. Ahmed signs in himself; never take a password in chat.
   If the Azure app can't be registered: ask Ahmed which he prefers, (a) an
   Outlook rule forwarding `software@localiq.com` mail to a Gmail plus n8n's
   IMAP trigger, or (b) adding a Gmail as a notification address inside
   LocaliQ (he has asked Jègil for the login).
5. Check the trigger's output field names (`subject`, `body.content`,
   `from.emailAddress.address`, `receivedDateTime`) match `parse.js`.
6. Test: run once by hand on the Billy Coston SMS (14 Dec, 00:50 UTC). Expect
   a new contact, owner set, one note, one task. Read it back in HubSpot.
   Then on the Dumar Hemingway SMS: expect a note on James Hemingway
   (270540954252) and no new contact.
7. Activate. Report in `docs/claude-inbox/to-chat.md`.

**Not in scope without Ahmed's yes:** backfilling the ~15 texters since 10 Dec,
deleting the Zoom Phone junk contacts, any bulk HubSpot change.

## Tests

`node test_parse.js` and `node test_pick.js` (no network).
