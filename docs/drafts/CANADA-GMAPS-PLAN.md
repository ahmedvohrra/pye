# Canada via Google Maps (Apify): scale plan

Draft, 2026-11-07. Nothing here has been run beyond the Toronto test.

## What the test showed (2026-11-06)

- Actor `compass/crawler-google-places`, free account, add-ons off, cap $3.50.
- 702 Toronto places, 471 real sites, **329 not in OSM at all**.
- 9 clean new leads after hand check. **About $0.39 per lead.**
- Google ranks popular places first, so later pages will yield less and
  overlap more. Treat every estimate below as a ceiling.

## Live price (read 2026-11-06, per scraped place)

| Plan | Per place | 10,000 places |
|---|---|---|
| Free | $0.004 | $40 |
| Starter (Thrill26) | $0.003 | $30 |

Add-ons stay off: no contact enrichment, no lead enrichment, no phones. We
scrape emails ourselves so the CASL provenance (page, date, notice) is kept.

## Staged rollout, stop if a stage costs more than $1 per lead

| Stage | Area | Places (est.) | Cost on Starter | Leads (est., ceiling) |
|---|---|---|---|---|
| 1 | Rest of Toronto + GTA (Mississauga, Brampton, Markham, Vaughan, Oakville) | 15,000 | $45 | 120 to 190 |
| 2 | Ottawa, Hamilton, Kitchener-Waterloo, London | 8,000 | $24 | 60 to 100 |
| 3 | Vancouver metro, Calgary, Edmonton | 15,000 | $45 | 100 to 180 |
| 4 | Winnipeg, Saskatoon, Regina, Halifax, Victoria, Kelowna, rest | 12,000 | $36 | 70 to 140 |
| | **Total** | **~50,000** | **~$150** | **~350 to 600** |

Quebec stays out (French language law). Each stage is its own run with
`maxTotalChargeUsd` set to the stage cost, so a run cannot overspend.

## Each stage, in order

1. Ahmed raises the Thrill26 monthly limit (it is at $19.14 of $19 until 23 Nov).
2. Ahmed runs the actor himself with the stage input I prepare
   (search terms: restaurant, cafe, bar, bakery; add-ons off; charge cap set).
3. I pull the dataset and run `gmaps_process.py`: dedupe against everything
   already scanned, scrape email with provenance, count stores (Google, OSM
   province, site postal codes), apply the ICP rule.
4. Hand check: drop national brands, wrong inboxes, non-restaurants, Quebec.
5. Measure cost per lead. Above $1, stop and report.
6. Verify the new rows with MillionVerifier (7,641 credits left, enough).

## Not decided yet

- Whether catch_all addresses go out in Canada (US list accepts them).
- Lawyer review of the CASL basis must still happen before any send.
