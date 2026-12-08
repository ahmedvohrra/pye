# Exa as a lead source

Exa is an AI search engine, attached to Claude as a connector (tool
`web_search_exa`). No API key in `.env`. It finds pages by meaning, so a query
describes the page wanted ("local news November 2026: restaurant group opens
its 5th location in Ohio") and results come back with dates and the key lines
pulled out. Every lead keeps its source URL as proof.

## Pricing (read live 2026-12-03, exa.ai/pricing)

- Free: 10 USD credit, resets on the 1st of every month. No card needed.
- Search: 7 USD per 1,000 (auto/fast), 4 USD per 1,000 (lite/instant), plus
  1 USD per 1,000 for each result above 10 and per page of text returned.
- Contact enrichment add-on: 0.02 USD per email, 0.07 USD per phone. Untested.
  Phones are out under our rules.
- No monthly plan; Growth is annual prepaid, price not listed.
- Our spend: about 4 to 5 USD in November, about 6.70 USD of the December
  credit by 2026-12-04. All inside the free credit. The connector does not
  show the balance; check the Exa dashboard.

## What it can and cannot give

Can: dated news, company profiles (`category:company`: site, size), people
(`category:people`: LinkedIn name and title), place records with a published
business email, full page text.

Cannot: personal emails. Those come from our free site scrape
(`pipeline/restaurant_email.py`) plus first@domain guesses, then
MillionVerifier.

## Results so far

| Run | Searches | Output | Files |
|---|---|---|---|
| Nov: new openings (news + company) | 50 + ~300 for sites/owners | 145 new ICP-fit leads, 81 with a usable email, 73 uploaded 2026-12-01 | `build/exa_emails.csv`, `build/exa_verified.csv`, `build/exa_upload_*.csv`, `build/exa_upload.log` |
| Dec 5: UK + Canada emails | 191 + free site scrape | 159 leads, 108 with an email, page URL stored, not verified | `build/exa_emails3_uk_ca.csv` |
| Dec: 8 signals | 160 + 331 for emails | 647 rows, 254 new US ICP-fit, 209 with an email (179 role inboxes), not verified | `build/exa_test2.csv` (gitignored), `build/exa_emails2.csv` |

Per signal, December (new + ICP fit, US unless noted):

| Signal | New + fit | Email | Verdict |
|---|---|---|---|
| New owner / investor | 26 | 18 | Best timing, owner usually named |
| Permits / liquor licences | 17 | 13 | Good timing, small |
| Hiring for a new store | 34 | 28 | OK; size often not stated |
| Hotel grab-and-go pantries | 59 | 58 | Many hotel groups; POS almost never shown |
| Dunkin' at host sites | 54 | 39 | Good finds; emails often reach the airport or concessionaire |
| SkyTab / SpotOn users | 48 | 40 | Weak: case studies mostly old or undated |
| New executive | 16 | 13 | Not worth running |
| UK openings | 75 | 56 (2026-12-05) | Strong; Adil Group (135 KFC), Queensway (30 Starbucks), DRG (30) |
| Canada openings | 84 | 52 (2026-12-05) | Area developers (25 to 50 units) have no email; page URL stored per email for CASL |

The 73 uploaded on 2026-12-01 had no results yet as of 2026-12-05. 21 of them
were catch-all addresses uploaded before the 2026-12-02 catch-all block.

## How to run it again

Scripts from these runs are in `spike/exa/`. They read and write a scratch
folder next to the script, so copy them into a working folder first. Order:
search with agents (Exa tool) -> `merge_t2.py` -> email search with agents ->
`merge_emails2.py` (free site scrape) -> `verify_exa.py` (MillionVerifier,
needs Ahmed's yes) -> `prep_upload.py` (live HubSpot, suppress, Instantly
checks) -> `upload_exa.py` (needs Ahmed's yes). Upload through
`instantly_api` so the catch-all guard applies.
