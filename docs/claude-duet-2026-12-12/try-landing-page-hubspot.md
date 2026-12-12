# /try/ landing page in HubSpot (12 Dec 2026)

Status: **draft, not published.**

## What exists
- A coded page template in HubSpot Design Manager (`pye-try-page.html`), built from the /ads/ page and the spec in `docs/drafts/try-page-2026-12-11.md`.
- A landing page draft, "Pye try page (60-day trial)", slug `try`, on the HubSpot subdomain `19497497.hs-sites.com/try`.
- Kept from the spec: noindex, UTM capture (source, medium, campaign, term), HubSpot tracking and GA4, 60-day trial copy. Removed: GTM-NRTCNQK, the Meta pixel Lead event and LocaliQ.
- The form still posts to the n8n webhook with `form: 'try_trial'`.
- Page images load from the live mypyepos.com/ads/assets/ folder.
- A duplicate draft made by an error was archived in HubSpot (can be restored).

## Still missing before it can go live
1. **Domain.** mypyepos.com is not connected to HubSpot, so the page can only live on the hs-sites.com subdomain for now. Connecting mypyepos.com in HubSpot is a choice for Ahmed and Jègil.
2. **Instantly visitor pixel.** The snippet was not found in the repo, mail or the live site. The template has a placeholder comment where it goes.
3. **n8n branch for /try/ sign-ups.** n8n has no branch for `try_trial`, so a /try/ sign-up sends no alert yet.
4. Publishing waits on a yes from Ahmed or Jègil.
