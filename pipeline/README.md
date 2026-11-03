# Pye decision-maker pipeline

Free, scriptable tooling for the three gaps in the Pye outbound build:
LLC-only FDD brands, independent restaurants, and email discovery.

Everything here runs against public sources with no API key and no paid credits.

## The finding that reframes the problem

Item 20 is **not one table**. Franchisors file several, and they are not equal.
Measured on the 2026 Dunkin' FDD (675 pages):

| Item 20 table | rows | rows with an email |
|---|---:|---:|
| operating outlets (Exhibit G-1) | 9,621 | 5 (**0.05%**) |
| signed but not yet open (G-2) | 225 | 225 (**100%**) |
| developers (G-3) | 54 | 54 |
| ceased / former (H-1, H-3) | 42 | 42 |
| transfers (H-2) | 37 | 23 |

The earlier read, "Dunkin' gives only an LLC entity and a store phone, no human
name", is true of G-1 and only G-1. G-2 has a **Franchisee** column with a real
first and last name and a **direct email** for essentially every row.

Those are also the best-timed leads in the file: someone who has signed a
franchise agreement and has not opened yet has to buy a POS and a kiosk before
they open. That is Pye's "new location opening" trigger, sourced for free, with
a mailbox attached.

## The build chain

Everything above finds contacts. These turn them into a send list, and they run
in a fixed order. `rebuild.py` runs all of it; do not run them individually.

    python rebuild.py

### `rebuild.py`
The steps in the one order that is correct, each reading what the previous one
wrote. Stops on the first failure, so a broken step leaves the last good
workbook in place rather than half-updating it.

Step 0 is `read_notes.py`, and it runs first for a reason: the workbook is the
only place the human-typed columns exist and step 5 deletes and rewrites it.

### `build_master.py`
Folds every source into `master.csv`: one row per contact, every column present,
blank where a step has not run. A blank is information, it says what to do next
on that row. `add()` never overwrites a filled value, so re-running is safe.

Also assigns the three signals that come free from the harvest: POS detected
(E), a delivery marketplace (F), and paid-for ordering software (G). When a row
qualifies for both F and G, G wins -- naming ChowNow reads as having looked,
naming DoorDash reads as having guessed.

Computes `units_seen`, how many locations of that operator we found, counted
from their own website. It is a FLOOR: we harvested 11 metros, so an operator
spread wider reads low, and a national chain with one outlet here reads as 1.

### `geo_filter.py`
Drops what is not a US restaurant. The Birmingham harvest pulled Birmingham,
England -- every one of its 341 rows carries a +44 phone. Flags only on positive
evidence (foreign dialling prefix, country TLD on the email domain or the
website) and leaves genuinely unresolved rows mailable, because an earlier,
blunter version pulled a real Birmingham *Alabama* restaurant. `--resolve`
fetches the site to settle the leftovers.

### `render_copy.py`
Writes the actual email onto every row, named and no-name variants. A row with
no sequence gets no copy. `display_name()` turns `5411 EMPANADAS LLC` into
`5411 Empanadas`. `name_belongs_to_inbox()` refuses to greet chris@ as Jennifer.

### `dedupe_business.py`
One contact per business. Losers are kept, not deleted, with `business_dupe`
naming who won, so a bounce has a documented second choice.

### `build_workbook.py`
The nine-tab xlsx a human opens. It is a view: everything in it is regenerated,
so edit the pipeline, not the file.

Three columns are the exception -- `note_status`, `note_owner`, `note`, amber,
pinned to the left of every row tab. They are the only place a human judgement
about a specific contact can live ("Jegil says skip this one", "replied, wants
a call in November"), and before they existed that information had nowhere to
go except a chat thread.

### `notes.py` and `read_notes.py`
The round trip that keeps those three columns alive.

    read_notes.py    workbook -> data/notes.csv    (step 0, before the overwrite)
    build_master.py  data/notes.csv -> master.csv  (section 4k)
    build_workbook.py                              (writes them back out)

`notes.py` holds the field names and the status vocabulary. The vocabulary is a
dropdown in the sheet on purpose: a free-text status column becomes "replied",
"Replied" and "reply recd" inside a week and stops being countable.

`do not contact` is a real block, not a label. `build_master` turns it into a
`blocked_reason` and `sendable()` refuses the row, so the sheet can stop a send
rather than merely record an opinion about one.

Two things that are easy to get wrong here, both found by testing the round trip:

- **The workbook wins, not `data/notes.csv`.** Step 0 reads the workbook over
  the top of the csv, so deleting a line from the csv and rebuilding brings it
  straight back. To remove a note, clear the cells in the sheet.
- **A blank cell only clears a note when every tab agrees.** The same address
  is on SEND READY, ALL CONTACTS and MY NOTES. Deciding tab by tab meant the
  last tab read, with its blanks, wiped what the first tab had just found, so
  `read_notes` gathers across all of them before deciding anything.

### `write_status.py`
Regenerates `docs/STATUS.md` from the data. Every hand-typed count in this
project has been wrong at least once, so none of them are hand-typed any more.

### `pos_detect.py`
Reads the ordering vendor off the restaurant's own site. Stores `pos_evidence`,
the exact matched string, and `pos_all`, every vendor found.

Every pattern is anchored to a hostname, and that is not cosmetic. The old
`\.olo\.` pattern matched Wix's internal feature flags
(`specs.restaurants.OLO.livesite`) and filed 137 Wix sites as Olo customers. Olo
sells to national brands; the rows it produced were single-site cafes, which was
the tell. Bare `bentobox` would have matched a bento box lunch on a menu.

### `recover_emails.py`
Second pass over rows that have a POS and no address. A sample of 80 recovered
14%. Writes back into the same `*_pos.csv`, filling `rest_email` only where it
is empty.

### `adopt_rescan.py`
Swaps a fresh `pos_detect` run into `data/raw/`, after showing the diff per
vendor and keeping the originals in `data/raw/pre-rescan/`.

It does not overwrite blindly. A site that failed to load comes back empty, and
an empty result is a missed fetch, not a correction -- so an old detection is
only discarded when it came from one of the patterns that actually changed.
Without that rule the first swap would have thrown away 20 correct Toast rows.

### `mail_domains.py`
One shared list of consumer mailbox domains. It used to live in two files and
they had drifted, so `rojo@bellsouth.net` was discarded by the scraper and
treated as personal by the deduper. Old ISP mailboxes are where owner-operated
independents live. Also holds the font-author addresses that ride along in
webfont copyright headers and used to be adopted as restaurants' own.

## Scripts

### `cards_lib.py`
Paginated search against MN CARDS (the free Minnesota FDD registry). Handles the
htmx `next-page` POST and the rotating `pageToken`, which is the only way past
the 500-row first page. `search(franchiseName=..., year=...)` returns document
rows with direct PDF URLs.

Result-set ceiling is ~2,500 per query, so partition by `year` for full coverage.
A full sweep found **4,463 Clean FDDs / 2,081 brands**, of which **372 are food
service**.

### `screener.py`
Scores one FDD on two signals, both of which remove the need for paid enrichment:

- `unique_emails`, franchisee emails printed in the Item 20 exhibits
- `unique_people`, distinct human names printed in those exhibits

```bash
python screener.py some_fdd.pdf
```

Name detection uses `name_gazetteer.json` (4,942 given names + 8,304 surnames
built from real Chicago business-owner records, so it keeps the South Asian
names that dominate franchisee lists) and `place_tokens.json` to reject
"Allen Park" / "Josh Birmingham Parkway" style false positives.

### `fdd_extract.py`
Downloads a brand's newest Clean FDD, classifies each Item 20 table, and writes
every row that carries an email or a phone.

```bash
python fdd_extract.py "Dunkin" -o dunkin_item20.csv
```

### `build_leads.py`
Turns that into a mailable list. Drops the operating-outlet table, keeps the four
tables that actually carry contacts, and pulls the franchisee name by **column
position** rather than by dictionary lookup.

```bash
python build_leads.py dunkin_item20.csv -o dunkin_leads.csv --brand "Dunkin'"
```

### `fdd_names.py`
For brands that print names but no emails -- the common case, and the shape
Jersey Mike's and Wingstop both have. One command, feeds the enricher.

```bash
python fdd_names.py "Wing-Stop" -o wingstop_names.csv     # 57 names
```

Warns you if the brand also prints emails (run `fdd_extract` first, it's free)
or if Item 20 is entity-only (skip the brand).

### `civic_resolve.py`
LLC → human, from free municipal open data. Business licensing is municipal, so
several cities publish the owner behind a licensed business even though the state
Secretary-of-State sites (CA, MA) are behind Incapsula and cannot be automated.

```bash
python civic_resolve.py --entity "CHICAGOLAND COMMISSARY"
#   William Colaianni   PRESIDENT   chicago   CHICAGOLAND COMMISSARY, LLC
#   John Luxem          MEMBER      chicago   CHICAGOLAND COMMISSARY, LLC

python civic_resolve.py --csv ../data/dunkin_mn_phase0_4to20band.csv \
       --col franchisee_entity -o resolved.csv
python civic_resolve.py --coverage
```

Coverage is **city-level, not national**. A miss means "not in a covered
jurisdiction", not "no such owner".

### `fdd_operators.py`
Turns any name-listing FDD into an enrichment-ready operator list. Parses each
outlet row into person + entity + city + state + phone, then **rolls up by the
human, not the entity**, because multi-unit owners register roughly one LLC per
store.

```bash
python fdd_operators.py ../data/jerseymikes_item20.csv --brand "Jersey Mike's"     --min-units 4 --max-units 20 -o ../data/jm_operators.csv
# 3,763 rows -> 97% parsed -> 2,339 entities collapse to 680 operators, 233 in band
```

### `email_graph.py`
Free cross-brand email graph. Multi-unit operators run more than one brand, so a
name solved in brand A answers brand B at zero cost. Grades matches: `high` when
the state agrees, `low` when only the name does (common names collide).

```bash
python email_graph.py add ../data/dunkin_contactable_leads.csv
python email_graph.py fill ../data/jm_operators.csv -o filled.csv
python email_graph.py stats
```

### `restaurant_email.py`
The restaurant approach: reach the business, not the entity. Primary route for
independents, fallback for operators with their own site. Never guesses a
domain; only reads sites reached through the restaurant's own listing. Grades
`owner_direct` > `business` > `freemail`.

```bash
python restaurant_email.py --site https://smoquebbq.com
python restaurant_email.py in.csv --name-col dba --city-col city -o out.csv
```

### `linkedin_find.py`
SERP lookup for a franchisee's LinkedIn before you pay an enricher. These
operators put the LLC in their own headline, which makes matching precise.
Requires `SERPER_API_KEY` (~$1/1,000 searches). This is the only script still on
Serper; the signal scripts moved to Apify so the routine work sits on one key.
Not needed unless you are running paid enrichment on franchise names, which the
measured results say not to do.

### `review_signal.py`
The missing signal source for the review sequences. Reads a store's Google
reviews through Apify and scores them into the four categories a kiosk honestly
fixes: accuracy, wait, the online-order collision, and staff attitude. Food
safety, freshness, order cancellation and accountability are deliberately not
scored -- a kiosk does not fix any of them.

Reads review **text**, not Google's topic chips. The chips skew positive: a
measured target store carried "helpful staff 6" and "wait time 6" as chips while
its worst review said "worst customer service from the employees to the manager"
and Google's own summary said service was "inconsistent". No negative-staff chip
existed at all.

Scores as a share of reviews read, never a raw count (measured spread across
four stores was 0% to 4.6%, so any fixed count would have been wrong).

```bash
python review_signal.py ../data/sendlists/sendlist.csv --dry-run          # cost only
python review_signal.py in.csv -o out.csv --name-col restaurant --city-col city
```

Independents only. Do not point it at the `D - opening a location` rows: those
stores have not opened, so they have no reviews, and `restaurant` on those rows
is the brand name.

### `job_signal.py`
Sequence A asserts "you have counter roles open", so this returns nothing rather
than a maybe. A row is only mailable when a result carries the restaurant's own
name **and** its city **and** a counter-facing role **and** a readable date.
Corporate careers domains are rejected: one careers site serves a whole
franchise system, so without the city test every operator would look like they
were hiring. Undated and stale (>45d) results are kept in the output for
inspection but get no sequence.

Runs on Apify's Google Jobs actor, same token as `review_signal.py`, ~$0.002 per
job returned and nothing charged for an empty search.

```bash
python job_signal.py in.csv -o out.csv --name-col restaurant --city-col city
```

### `enrich.py`
The only step that costs real money, and it runs last. FullEnrich / BetterContact
waterfall with a cache, a spend cap, `--limit` for the 50-free-credit test, and
`--dry-run`. Prints YOUR hit rate so you judge on that, not the vendor's.

```bash
python enrich.py ../data/jm_operators.csv --dry-run
python enrich.py ../data/jm_operators.csv --provider fullenrich --limit 50 -o out.csv
```

## Which script for which brand

Run `screener.py` (or read `data/fdd_brand_screen.csv`) first, then:

| screener says | do this | cost |
|---|---|---|
| 20+ emails | `fdd_extract.py` -> `build_leads.py` | free |
| 5-19 emails | same, plus `fdd_names.py` for the rest | free |
| 15+ names, few emails | `fdd_names.py` -> paid enricher | ~$0.06/contact |
| neither | skip the brand | - |

Measured end to end: Dunkin' -> 242 contactable rows (187 with name + email),
Wingstop -> 0 from `build_leads` (correct: no emails) but 57 names from
`fdd_names`.

## Sources that do NOT work (verified, don't retry)

| Source | Result |
|---|---|
| CA Secretary of State | Incapsula JS wall |
| MA Corporations Division | Incapsula JS wall (same as CA) |
| OH Secretary of State | 403 |
| NH Secretary of State | 403 |
| FL Sunbiz web pages | Cloudflare interstitial |
| Bizapedia | human-verification page |
| OpenCorporates API | requires a paid token |

Sources that **do** work without a key: MN CARDS, and Socrata portals
(`data.cityofchicago.org`, `data.ny.gov`, `data.colorado.gov`, `data.ct.gov`,
`data.texas.gov`, `data.nola.gov`, county MD portals).

Florida publishes full registry bulk data including up to 6 officers per entity
over free SFTP, the web pages are Cloudflared but the SFTP is not. Not wired up
here; worth doing if the list ever concentrates in FL.

## Caveat on paid enrichment

59% of the franchisee emails recovered from the Dunkin' FDD are personal
free-mail addresses (gmail, yahoo, hotmail, aol). Person-database providers index
*business* email. Vendor-quoted match rates of 87-95% are measured on staff at
mid-size companies with corporate domains, which is not this population. Budget
for a materially lower rate on franchisee LLCs and test on 50 free credits before
committing.

### Nationwide location data (OpenStreetMap)

Run in this order, then rebuild:

```
python osm_us_food.py            # ~1h+, resumable; one CSV per state in data/locations/osm_us_food/
python osm_units.py              # recount locations for rows failing the 3+ rule -> data/locations/osm_units.csv
python rebuild.py                # build_master section 4e2 lifts units_seen from osm_units.csv
python osm_discover.py           # operators with 3-15 stores not yet in the list
python enrich_new_operators.py   # POS + published email for those
```

`osm_units.py` reads `master_with_copy.csv`, so it needs one rebuild before it
(to know which rows fail) and one after (to apply the counts). A website match
only counts when the restaurant's name also matches that site, or the site is
listed in `data/locations/site_owner_verified.csv`.

