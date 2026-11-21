# Dealer list: first 100 (2026-11-17)

File: `dealers-first-100.csv`. A separate list from the restaurant pipeline. Nothing has been sent, and no Instantly campaign exists for it.

## Counts

| | |
|---|---|
| Dealers | 100 |
| With a brand evidence URL | 100 (87 load cleanly; 13 block bots with 403/406 but were read at research time) |
| Named decision-maker | 80 |
| With an email | 84 (73 from published pages, 11 from Apollo) |
| MillionVerifier `ok` (mailable) | **47** (39 of them to a named person, 28 of them priority A) |
| Catch-all / unknown | 29 / 8 (kept, but not counted as mailable) |
| Invalid | 1 (address removed) |

Apollo (2026-11-17): a free search on the 25 dealers with no email found 11 decision-makers. 3 emails were already unlocked on the account; 8 were revealed for 8 credits (606 to 598). MillionVerifier passed 5 of the 11 as ok; the other 6 are on catch-all domains. `email_source_url` says "Apollo" for these.

Priority: A 68, B 30, C 2.

**By brand** (a dealer counts under every brand it sells):
Shift4 family (SkyTab, Shift4 Dine, Harbortouch, Future POS, Restaurant Manager, Focus) 57, Clover 28, SpotOn 27, Genius/Heartland 21, Toast 6.

**By state:** FL 13, CA 8, NY 7, TX 6, OH 5, CO/MA/TN/VA 4 each, IL/MI/NC/SC 3 each, 23 more states with 1 or 2.

## How it was found (all free)

- Dealers' own SkyTab, Shift4 Dine and Harbortouch pages, found by "authorized SkyTab dealer" / "Shift4 Dine partner" searches by state. This gave the most dealers.
- SpotOn's public dealer locator (spoton.com/dealers) and SpotOn-hosted dealer microsites (`*.website.spoton.com`).
- Genius dealer pages and the geniusforrestaurants.com partner site.
- Clover and Toast reseller pages, plus a few state restaurant association and chamber directories.
- Names came from About/Team pages, LinkedIn search snippets, NRN articles and Alignable profiles. Each non-website name source is in `notes`.

Cost: 48 MillionVerifier credits for 86 checks (6,661 before, 6,613 after, read live; MV did not charge for some results) and 8 Apollo credits. Nothing else paid.

## Flags before anyone mails

- **FPS SkyTab POS (FL) already lists "Pye Kiosk" on its site.** It may already be a Pye dealer. It is marked DO NOT MAIL until Jègil confirms.
- Several dealers already sell a kiosk (SkyTab Kiosk, Genius Kiosk). Pitch Pye as POS-agnostic, not as their first kiosk. `notes` flags each one.
- Two names (Florida POS Systems, Merchant Solutions Corp) come only from data-broker pages. Treat them as weak.
- 29 of the 47 ok emails are generic (info@, sales@). Expect lower reply rates there.

## Gaps

- 47 of 100 are mailable now. Of the other 53, 16 have no email and 37 are catch-all/unknown. Apollo has nothing more for the 16: they are not in Apollo or only junior staff are listed. Another Apollo address on a catch-all domain would verify the same way, so Apollo cannot fix those 37.
- Toast is thin (6): Toast sells direct and has few independent resellers.
- The West and the Plains are thin compared with the East Coast and Florida.
- Unit or merchant counts per dealer are rarely published, so "size" in `fit_reason` is often years in business or territory instead.

## Email draft

`dealer-first-touch-email.md`, about 80 words, no em-dashes.
