# Cash-heavy restaurants: how to find them and reach an owner (2026-12-09)

Research only. Nothing paid was run, nothing was signed up for.

**The honest starting point.** No public source measures a restaurant's cash share. In 2025 cash was about 14-16% of all US consumer payments, and five of every six cash payments were under $25. A 40-80% cash restaurant is rare. Expect to find them among low-ticket counter-service places in low-income, immigrant and rural areas (taquerias, Chinese takeout, chicken and fish, Caribbean, pupuserias, panaderias, diners). Every method below gives a proxy, not a measured cash share.

## Ranked methods

| # | Method | How it finds cash-heavy places | How we get an email | Cost per 100 restaurants | Expected yield | Main risk | Sources |
|---|---|---|---|---|---|---|---|
| 1 | **Segment-first brand census** from our own free OSM US food dump (`data/locations/osm_us_food`, 51 state files, ~476k rows) | Keep only high-unbanked metros (FDIC list below) and cash-heavy cuisines (name keywords: taqueria, taco, pollo, chicken, fish, wok, china, jamaican, pupuseria, panaderia, donut). Group by website domain or name, keep brands with 3-50 units. Add free cash evidence per brand: OSM payment tags (#3), our `cash_signal.csv`, SkyTab tenders (#4) | `restaurant_email.py` site scrape, then LLC name + city licence for the owner (the route that worked in Chicago) | $0 to build. Email: $0 by site scrape. Paid enrichment only with a yes | Probably hundreds of 3-50 unit candidates across 8 metros (not counted yet). Owner email rate low: the 17-chain test found almost none | It picks likely cash-heavy places, it does not prove cash share | FDIC table A.4, Fed Diary 2026 (below) |
| 2 | **Google review text** for "cash only", "cash discount", "ATM", "card fee" (via Apify `compass/crawler-google-places`, read by our existing `review_signal.py`) | Customers mention cash rules in reviews. Per-store evidence, scalable | Same as #1 | About $5 per 10,000 reviews on the free plan (actor page, 2026-12-09), so 100 stores x 100 reviews is about $5 plus place fees. Paid: needs Ahmed's yes and a live price read | Not measured. Likely high for cash-only places, low for places that take cards | Places that take cards rarely get "cash" mentions | apify.com/compass/crawler-google-places |
| 3 | **OSM payment tags** (`payment:cash=only`, `payment:credit_cards=no`, `payment:cards=no`) | Mapper-entered fact | Website on the tag, then site scrape | $0 | Downloaded 2026-12-09: 527 US food venues (232 `payment:cash=only`), 189 with a website. Top: Chinese 58, pizza 37, Mexican 36; NY 53, CA 30 | Mostly single sit-down or takeout places, and only ~0.1% of US food venues are tagged. Seed and evidence, not a list | wiki.openstreetmap.org/wiki/Key:payment, taginfo.geofabrik.de/north-america:us |
| 4 | **SkyTab storefront tenders** (free public store JSON, `oloapi.shift4payments.com/api/v1/public/location/<key>`) | Each store lists its tenders: `CASH` (pay cash at pickup) and/or `NON_CASH` | The same JSON carries the store's contact email (already used by our storefront pipeline) | $0 for our ~545 known SkyTab storefronts | Weak so far: an 80-store sample returned only 4 stores (76 errors, cause not checked), and all 4 were card only | Shows that a place accepts cash, not that it is cash-heavy | Checked live 2026-12-09 |
| 5 | **Dual pricing / cash discount detection** | All four POS run it: SkyTab "Advantage Program" (dual pricing, supplemental fee or cash discount), SpotOn Dual Pricing, Toast Dual Pricing (new US customers only, 4% default), Clover Cash Discount (1-5%) | n/a | n/a | Low. Online pages show the card price. Toast gives online orders the discount only when the guest pays cash in store. Shift4 says dual pricing may not suit its online revenue center | Dual pricing means the owner dislikes card fees, not that guests pay cash. A Boston Fed paper found cash discounts do not move card users to cash | shift4.zendesk.com/hc/en-us/articles/15676624498323, spoton.com/blog/dual-pricing-aka-cash-discounting, support.toasttab.com/en/article/Toast-Dual-Pricing-FAQ, blog.clover.com (Clover Cash Discount), bostonfed.org WP 26-2 |
| 6 | **Google Maps "Payments" attribute** | Google has a "Cash-only" attribute, and Places API (New) exposes `paymentOptions.acceptsCashOnly` | n/a | Official API: $40 per 1,000 (Text Search Enterprise + Atmosphere), 1,000 free a month | Apify route is dead: in our own Oct-Nov 2026 Apify runs (521 places) `additionalInfo` held only "Accessibility", zero "Payments" (Google hides it from logged-out users, as the actor page warns) | Google's terms forbid storing business names or addresses, so a lead list built from the official API breaks them | developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places, developers.google.com/maps/billing-and-pricing/pricing, developers.google.com/maps/documentation/places/web-service/policies, support.google.com/business/answer/9049526 |
| 7 | **Yelp "Accepts credit cards"** | Yelp attribute | n/a | Premium plan only: $643 a month (Base $229 and Enhanced $299 lack it). 30-day trial with 5,000 calls; plan for the trial not stated | Unknown | Short caching limit (24 hours per secondary sources, not checked on Yelp's own terms) and display rules; likely not allowed for a lead list | business.yelp.com/data/products/places-api, docs.developer.yelp.com/docs/plans |

**Targeting data (decides where to run #1, not a list):**
- FDIC 2023 unbanked households (national 4.2%). States: MS 9.4, LA 8.0, DC 7.2, GA 7.0, IL 6.6, TX 6.5, AR 6.4, OK 6.2, NV 6.1. Metros: Memphis 15.2, New Orleans 9.9, Houston 9.4, Columbus OH 7.2, Cincinnati 6.6, Las Vegas 6.2, Atlanta 6.0, Little Rock 6.0, Oklahoma City 5.5, Cleveland 5.4, Louisville 5.4, New York 5.4. Metro confidence intervals are wide. Source: fdic.gov/household-survey/2023-fdic-national-survey-unbanked-and-underbanked-households-appendix-tables (tables A.3, A.4).
- Fed Diary of Consumer Payment Choice 2026 (2025 data): households under $100k pay cash for about 17% of payments, over $100k about 9%. Rural people make 9 cash payments a month, urban and suburban 6. Age 55+ make 10, age 18-24 make 2. Source: frbservices.org/binaries/content/assets/crsocms/news/research/2026-diary-consumer-payments-choice.pdf
- Boston Fed WP 26-2 (Greene, Shy, Stavins): card surcharges are concentrated at gas stations and food places. Source: bostonfed.org/-/media/Documents/Workingpapers/PDF/2026/WP2602.pdf

**Looked for, found nothing usable:** ATM placement operators publish no merchant lists. State sales-tax data is not published per business by payment type.

## Recommended first test (free)

Method #1, 100 brands.
1. From `data/locations/osm_us_food`, take 8 metros: Houston, Memphis, New Orleans, Atlanta, Chicago, New York, Las Vegas, Columbus OH.
2. Filter by cash-heavy cuisine keywords in the name. Group by website domain (or name), keep 3-50 units.
3. Add free cash evidence: the 527 OSM-tagged venues, `build/cash_signal.csv`, SkyTab tenders.
4. Run `restaurant_email.py` on the brand websites.
5. Report: brands found, share with any cash evidence, share with an owner email (not info@).

Cost: $0. If the owner-email rate is poor, the next step is the paid review check (#2) on the top 100, about $5-10, only after a yes and a live price read.

## Caveats

- No method measures the 40-80% cash share. Ranking is by likelihood.
- Cash-only places skew to single units. Most 3+ unit brands take cards, so for them cash share can only be inferred.
- Owner emails for regional brands are scarce (the 17-chain test found almost none).
- Not verified: whether Apify ever returns a "Cash only" key; Yelp's API field names; SpotOn storefronts (CloudFront 403 to plain requests); Yelp's own terms text; why 76 of 80 SkyTab store lookups failed.
