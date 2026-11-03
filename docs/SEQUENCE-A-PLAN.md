# Sequence A: operators hiring counter staff

Written 11 October 2026. The plan for building a **new** list from Indeed job
postings, rather than checking a job signal against the list we already have.

The direction matters. `job_signal.py` went list to job, and its hardest
problem was that a national brand runs one careers site, so "Jersey Mike's is
hiring" is true somewhere in America every day and says nothing about the
operator being mailed. Starting from the posting removes that problem: the
posting names one employer, in one city, with one website.

---

## The flow

```
Indeed search          kaix/indeed-scraper, basic mode, fromDays 1-7
      |                $0.05 per 1,000 jobs on Starter
      v
job_leads.py           free. Drops staffing agencies, franchisor head
      |                offices, non-restaurants, expired postings, rows
      |                with no company website, and anything already on
      |                the main list. Collapses postings to operators.
      v
ICP gate               free. Existing count_locations / verify_units on
      |                company.urls.website. 3+ locations, or Shift4 or
      |                SpotOn at any size.
      v
enrichment             ~$0.09 per verified email. THE EXPENSIVE STEP, and
      |                the reason everything above it is a filter.
      v
MillionVerifier        existing
      |
      v
HubSpot suppression    existing
      |
      v
sequence A in Instantly
```

The ordering is the whole design. The scrape is nearly free and the
enrichment is not, so every row that can be killed for free must be killed
before it reaches enrichment.

---

## The actor

`kaix/indeed-scraper`. Verified on the pricing page on 11 October 2026:

| Plan | Price per 1,000 jobs |
|---|---|
| Free | $0.05 |
| **Starter (ours)** | **$0.05** |
| Scale | $0.04 |
| Business | $0.04 |

That is **$0.00005 a job**. The actor that cost us $94.50 was
`orgupdate/google-jobs-scraper` at **$0.18 a job**, 3,600 times more, and it
ignored `maxItems`. This one documents `maxItems` as a real upper limit and
also honours a maximum cost per run, so there are two independent guards.

**The price still gets read live before any paid run.** The $94.50 happened
because a number was trusted instead of checked, and a published price is not
the same thing as the price charged to this account.

### Why basic mode, not rich

`company.urls.website` is the field the entire sequence depends on, and it is
present in **basic**. Rich mode adds `signals.numHires` and `locationCount`,
which are useful but not load-bearing, and it costs a lot to get them:

- rich returns about **600 jobs per search, about half of them sponsored**
- basic returns **1,000 or more**, with no sponsored padding
- sponsored placements "can fall outside the keyword, the title expression,
  the location, and the filters", so half a rich run is noise we then pay to
  filter out

Basic. If the pilot shows we badly want `numHires`, one rich run can be added
later for the shortlist only.

---

## The pilot

One run, `build/apify/indeed-pilot-input.json`:

```json
{
  "keyword": "title:(\"cashier\" or \"counter\")",
  "location": "United States",
  "country": "US",
  "sort": "date",
  "fromDays": "7",
  "maxItems": 1000,
  "searchMode": "basic",
  "proxyConfig": { "useApifyProxy": true }
}
```

**Cost: 1,000 jobs x $0.05/1,000 = $0.05.** Set *Maximum cost per run* to
**$1** in the run options as well. That is a separate field from the input
JSON and it is the structural guard: at $1 the run stops itself at 20,000
jobs, twenty times more than we are asking for.

Then:

```
python pipeline/job_leads.py <dataset>.json -o build/job_candidates.csv
```

### What the pilot is actually measuring

Four numbers decide whether this sequence is worth building, and none of them
can be guessed:

1. **Restaurant share.** A cashier works in grocery, fuel, pharmacy and
   retail. How much of a generic cashier search is food?
2. **Website fill rate.** `company.urls.website` is nullable. Rows without it
   are dropped, never guessed at: domain-finding from a company name was
   measured on this project at a 5% real hit rate and 55% wrong-company
   false positives.
3. **Operator share.** How much is staffing agencies and franchisor head
   offices.
4. **Postings per operator.** Four counter roles at one operator is one lead
   with a stronger signal, not four leads.

Together they give cost per usable lead. If restaurant share is low the fix is
a keyword change and another five cents, not a redesign.

---

## Problems, and what each one is answered with

| Problem | Answer |
|---|---|
| A published price is not the charged price | Read the live per-event price from the Apify API before any paid run, as `job_signal.py` already does |
| An actor can ignore `maxItems` | Set `maxItems` **and** a $1 maximum cost per run. Two guards, independent |
| Indeed caps results per search, so one national run is an arbitrary slice | Fine for a pilot. For coverage, split by metro or state and run per area |
| Most cashier posts are not restaurants | Filter on `company.industry` plus a food-word test on name and industry |
| Most restaurants hiring a cashier are single-site, and ICP wants 3+ | Unknown until the pilot. `company.size` and `locationCount` give a cheap pre-filter before the real unit count |
| `company.urls.website` is sometimes null | Drop the row. Never guess a domain from a name |
| Staffing agencies post on the operator's behalf | Name and industry blocklist in `job_leads.py` |
| A brand's post is corporate, not the franchisee | Any company website on a franchisor domain is dropped. We cannot reach the franchisee through it anyway |
| Sponsored jobs ignore the search filters | Basic mode, which does not pad with them |
| The signal goes stale fast | `fromDays` 1 or 3 once live, `sort: date`, and run it on a schedule rather than once |
| The same operator shows up repeatedly across runs | Dedupe by domain against the main list and previous runs, which `job_leads.py` already does for the main list |
| "You have roles open" must be true | Store the job key, URL, title and posted date on the row. Re-check `signals.isExpired` by `jobKeys` lookup before send if more than a few days pass |
| The email reads as "fire your staff" | The offer sentence ties the kiosk to shifts you can't fill, and touch 2 says staffing stays the operator's choice |
| Enrichment is the real cost | It runs last, on rows that already passed every free filter |

---

## Cost model

Per 1,000 jobs scraped: **$0.05**. Everything after that is the existing
pipeline, where the only paid step is enrichment at roughly $0.09 per
verified email.

So the cost of this sequence is almost entirely the cost of enriching
whatever survives the filters. If 1,000 postings yield 60 ICP-passing
operators, the scrape is 5 cents and the enrichment is about $5.40. The
scrape is not the thing to worry about; the ICP pass rate is.

---

## What Jegil needs to know

1. **This is a new list, not the 1,270.** Different leads, different signal,
   its own campaign.
2. **The angle is sharper than the live five**, and he should sign off on the
   wording before it sends. "You're hiring counter staff, here is a kiosk" is
   a more direct message than "you run several locations", and a minority of
   operators will read it as a suggestion to cut staff. The copy answers that
   in touch 2, but it is his brand making the argument.
3. **It needs to run on a schedule.** A job posting is perishable. A one-off
   run wastes the signal; weekly keeps it true. That is a small recurring
   spend, pennies per run, and it needs his yes once rather than every time.
4. **Replies will be different from the main list.** Expect more "so you want
   me to fire people" and more "what does it cost". He needs an answer ready
   for both, and the second one is still blocked on him naming a price.
5. **The ROI argument is available but not usable yet.** `roi_model.py`
   inverts the question to "how many minutes of counter time a day does the
   kiosk have to remove to pay for itself", which is exactly the argument this
   audience responds to, and it needs no vendor claim. It needs a price. Until
   he names one it stays out of the copy.
6. **Volume is unknown and will not be promised.** The pilot measures it.

---

## Still to build, after the pilot says go

- The ICP gate wired onto `build/job_candidates.csv` using the existing
  `count_locations.py` and `verify_units.py`
- Enrichment on survivors only, with a cap
- `source: 'indeed_jobs'` added to the master build so these rows flow
  through `rebuild.py` like every other source
- Evidence columns (`job_key`, `job_url`, `job_title`, `job_posted`) and a
  preflight rule that refuses to render sequence A without them
- An Apify schedule, once the yield is known
