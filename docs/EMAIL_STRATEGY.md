# Reaching the inbox: every route, ranked

Written 2026-09-06. The question is not "which enrichment vendor". It is "what
handle do I actually hold on this person, and which handle leads to a mailbox".

## The handles you hold

From an FDD row you get: **person name**, **franchisee LLC**, **store address**,
**store phone**, **brand**, **unit count**. From a civic licence row you get:
**owner first/last**, **title**, **legal entity**, **DBA**, **address**.

Every route below is just a different handle. If one fails, another may not.

---

## The routes, cheapest first

| # | Route | Handle it keys on | Cost / row | Yield | Status |
|---|---|---|---|---|---|
| 1 | FDD prints the email | none needed | free | 100% within a brand that does it, ~5% of brands | **measured, shipped** |
| 2 | Cross-brand email graph | person name | free | grows with every brand screened | **shipped** |
| 3 | Civic licence owner | LLC / DBA | free | 100% in a covered metro, 1% on a national franchise list | **measured, shipped** |
| 3b | OpenStreetMap venue data | city name | free | **63% of venues carry a website**, 2% an email | **measured, shipped** |
| 4 | Restaurant's own website | OSM domain | free | **28% measured, n=40** | **shipped** |
| 5 | LinkedIn via SERP, then enrich | LLC + surname | ~$0.06 | finds the profile, but enrichment then returns the franchisor domain | **shipped, low value** |
| 6 | Person-database, franchisee (no domain) | name + LLC | ~$0.06 | **0/8 raw, 0/6 vs ground truth** | **tested, rejected** |
| 6b | Person-database, independent (real domain) | name + domain | ~$0.06 | **60% measured, mostly DELIVERABLE** | **tested, works** |
| 7 | Press / local news | name + brand + city | ~$0.01 | gives the real company, not the shell | manual today |
| 8 | Job postings | LLC | ~$0.001 | doubles as the hiring trigger | not built |
| 9 | Store phone | none needed | free | 100% | Pye's SDR, not Ahmed |

---

## The thing that actually explains the whole problem

**Franchise operators and independents are mirror images.**

|  | identity (who is the human) | email (how to reach them) |
|---|---|---|
| **Franchise operator** | **easy**, the FDD names them | **hard**, the entity is a shell LLC with no domain |
| **Independent restaurant** | **hard**, no FDD exists | **easy**, it is a real business with a real website |

That is why every attempt to solve both with one method failed. A franchisee's
"company" is `JM Sylva, LLC`, which has no website, no staff directory and no
corporate mailbox, so the business-email databases have nothing to return. An
independent's company is the restaurant itself, which has a website, a catering
address and a Google listing.

So run two different motions, and let each cover the other's weakness:

- **Franchise:** FDD gives you the name for free. Spend on email.
- **Independent:** civic data gives you the name for free. Scrape the email for
  near-free.

Between them you get volume. Neither alone does.

---

## Why domain-guessing keeps failing, with a fresh example

Verified again on 2026-09-06 while testing this: searching "Capstone Hospitality
Group", a genuine Jersey Mike's operator in Houston, surfaces
**capstone-hospitality.com**, which is a *membership sales firm for private
clubs*. Different company, real website, real emails on it. A waterfall that
trusted that domain would return verified-looking addresses for total strangers.

This is the same failure as the 2026-08-31 test (55% wrong-company). The rule
stands: **never guess a domain from an entity name.** `restaurant_email.py`
avoids it structurally by only reading sites it reached through the restaurant's
own listing.

---

## Route notes

### 1. FDD prints the email (free, best)
Some franchisors print franchisee emails in Item 20. Dunkin' prints 252. Run
`screener.py`, and where it reports emails run `fdd_extract.py` + `build_leads.py`.
Nothing else comes close on cost or accuracy, and 59% of those addresses are
personal Gmail/Yahoo that no paid database would have returned.

### 2. Cross-brand email graph (free, compounds)
Multi-unit operators frequently run more than one brand. If a person appears in
brand A's FDD with an email and in brand B's with only a name, brand A's email
answers brand B. Costs nothing, and every brand screened makes the next one
cheaper. `email_graph.py`.

### 3. Civic licence owner (free, metro-bound)
100% inside Chicago. 1% against the New England-heavy Dunkin' list. Use it where
you choose the geography, not where you inherit it.

### 4. The restaurant's own website
The route you asked about, and the right one for independents. Grades what it
finds: `owner_direct` > `business` (info@, catering@) > `freemail`. Do not treat
a freemail hit as failure; for an independent, the owner's Gmail on the contact
page is usually the best address in existence.

On a 5-site sample of well-known Chicago restaurants, 2 published a usable email.
Big-name places use contact forms; smaller independents publish addresses more
often, so expect better than 40% on the actual target list, but measure it.

### 5. LinkedIn, then enrich
These operators put the LLC in their own headline, which makes matching precise:
"Scott Agan - Managing Partner - Capstone Hospitality Group LLC Jersey Mike's
Subs" carries both FDD fields verbatim. But coverage is thin. A spot check of 9
randomly sampled 4-20 band LLCs returned no personal profile; the profiles that
do exist skew to the larger operators. LinkedIn **company** pages exist more
often than personal ones (Chitown Subs, AJ Subs, JMKM Management Group all have
one), so search for both.

### 6. Person-database: TESTED, and it does not work here

Ran FullEnrich against the real lists on 2026-09-06. 5 credits spent, 45 left.
Three tests, and the verdict is not close.

**Test A, shell LLC company name (8 Jersey Mike's operators).**
0 of 8 found. 0 credits charged. The FDD entity name returns nothing.

**Test B, with a LinkedIn URL (3 confirmed franchisee profiles).**
3 of 3 "found", and all 3 were wrong in the same way:

| person | what FullEnrich returned | status |
|---|---|---|
| Robert Tedesco (Great Subs LLC) | robert.tedesco@jerseymikes.com | DELIVERABLE |
| Scott Agan (Capstone Hospitality) | scott.agan@jerseymikes.com | CATCH_ALL |
| Allan Simmons (multi-unit owner) | allan.simmons@jerseymikes.com | CATCH_ALL |

All three are **franchisees**, not Jersey Mike's corporate staff. The provider
resolved person -> company -> domain -> `first.last@domain`, and because their
LinkedIn says "Jersey Mike's Subs", the domain it resolved was the **franchisor's**.
One came back marked DELIVERABLE, which is the dangerous part: it looks verified.

Mailing those does not reach the operator. It reaches Jersey Mike's head office,
which is actively worse than not mailing, since it shows a vendor soliciting
their franchisees.

**Test C, ground truth (6 Dunkin' operators whose real email I already had from
the FDD).**

| person | true email (from FDD) | FullEnrich returned |
|---|---|---|
| Jagadish Patel | sjd2602@gmail.com | nothing |
| Jennifer Deluca | chris@everydaycoffee.net | jenn@everydaycoffee.net |
| Jamal Awale | jawale03@yahoo.com | nothing |
| Jeetendra Yadav | jeeten@engineer.com | nothing |
| Eugene Kang | kang.eugene89@gmail.com | nothing |
| Ofir Ventura | ofirventura@yahoo.com | nothing |

**0 of 6 matched.** Five returned nothing at all. The one hit,
`jenn@everydaycoffee.net`, is at least the right company and may well be a valid
second address for her, so it is not garbage, but it is not the address the
franchisor has on file either.

**Verdict: do not buy credits for the franchise-operator lists.** This is not a
vendor problem and switching to BetterContact will not fix it, because it is the
same architecture: person -> company -> domain -> pattern. The architecture
assumes the person works at a company with its own mail domain. A franchisee
does not. Their company is a shell LLC with no domain, and the only domain
anyone can associate with them is the brand's.

`enrich.py` now rejects any result on a franchisor domain rather than returning
it, so the failure cannot leak into a send list.

The 45 remaining free credits are better spent testing the **independent**
restaurant lists, where the business genuinely owns its domain.

### 6b. The same provider, on independents: 60%

The franchise test failed because there was no domain. So I built the missing
piece and re-tested with one.

**How the input gets built** (`independents.py`, Chicago, all free):

```
OSM Overpass       4,741 venues, 1,868 independents with a real website
Chicago licences  11,664 active retail-food licences
join on venue name -> 1,084 matched
+ owner table      -> 1,077 rows with owner FIRST, LAST, TITLE and a REAL DOMAIN
```

**FullEnrich on 15 of those rows: 9 found (60%), 9 credits.**

| owner | domain | returned | status |
|---|---|---|---|
| Thomas Tunney | annsather.com | tom@annsather.com | DELIVERABLE |
| William Kim | urbanbellychicago.com | bill@urbanbellychicago.com | DELIVERABLE |
| January Overton | jackalopecoffee.com | january@jackalopecoffee.com | DELIVERABLE |
| Melissa Basilone | perkolatorcoffee.com | melissa@perkolatorcoffee.com | DELIVERABLE |
| Asana Nakornchai | biteskitchen.com | asana.n@biteskitchen.com | DELIVERABLE |
| Kori Crockett | gaslightcoffee.com | kori@gaslightcoffee.com | HIGH_PROBABILITY |
| Dan Weiss | dollop.coffee | dan@dollopcoffee.com | DELIVERABLE |
| Marc Jacobs | beatrixrestaurants.com | mjacobs@lettuce.com | HIGH_PROBABILITY |

Eight of the nine are clearly right. Thomas Tunney really does own Ann Sather.
Marc Jacobs at `lettuce.com` is correct too, Beatrix belongs to Lettuce Entertain
You. Only `sarap@eesor.com` looks doubtful, and it was flagged CATCH_ALL.

**Same vendor, same API call, 0% on franchisees and 60% on independents.** The
variable is the domain, not the vendor. That is the whole finding.

### 7. Press and local news
Works, but returns identity rather than an inbox. Useful to recover the real
operating company behind a shell LLC, which then feeds routes 5 and 6. Worth
automating with SERP + a cheap model only after the free routes are exhausted.

Caution: it can disagree with the FDD. The FDD lists "Steven Brooks" for DMR
Holdings; press coverage of the same franchise names Andrew Brooks and Ryan
Hendrix. Treat the FDD's "primary contact" as one principal among several, not
necessarily the decision-maker.

### 9. The store phone
Every FDD outlet row has one. Ahmed cannot use it from Pakistan, but it is not
worthless: it is a complete, free, 100%-coverage channel for **Pye's own SDR**.
Worth handing over as part of the deliverable rather than discarding.

---

## The order to actually run

1. `screener.py` the brand. If it prints emails, take them and stop.
2. Check the cross-brand graph for names already solved elsewhere.
3. If the target is an independent or an operator with their own site, run
   `restaurant_email.py`.
4. `linkedin_find.py` on what remains, to upgrade rows before paying.
5. `enrich.py --limit 50` and read the number.
6. Whatever is still unresolved: hand the store phone to Pye's SDR rather than
   spending more per row.

Only step 5 costs meaningful money, and it runs last, on the smallest remaining
set.

---

## 7. Research round two (2026-09-07): sizing and deliverability

### OpenStreetMap is the backbone, and it is national
Overpass is free, needs no key, and carries the venue's real website. Restaurants
with a website on file, measured per metro:

| metro | venues with a website |
|---|---:|
| New York | 13,271 |
| San Francisco | 1,499 |
| Houston | 1,408 |
| San Diego | 1,375 |
| Philadelphia | 1,051 |
| Chicago | ~2,500 |
| Portland | 1,290 |
| Denver | 959 |
| Atlanta | 690 |

Twelve metros counted so far come to **21,543 venues with a website**, and four of
the biggest (Los Angeles, Dallas, Seattle, Boston) timed out and are not in that
total.

One query gotcha, and it silently costs you most of a city: **do not pin
`admin_level=8`.** It is correct for Chicago but wrong for consolidated
city-counties and boroughs. San Francisco returns 372 venues pinned and 3,823
unpinned; New York returns nothing pinned and 27,972 unpinned. `independents.py`
now tries pinned first and falls back.

### The harvested emails are real mailboxes
MX-checked all 297 unique domains behind the Chicago emails:

| | share |
|---|---|
| valid MX (mailable) | **96%** |
| Google Workspace | 56% |
| Microsoft 365 | 21% |
| other host | 17% |
| personal free-mail | **2%** |

Contrast the franchise side, where 59% were personal Gmail or Yahoo. Independents
run proper business mail. This is the deliverability answer, and it favours
independents heavily.

### Pattern-guessing is dead here too
Of the emails harvested, 45% are role mailboxes (`info@`, `hello@`, `catering@`)
and only 1-2% follow `first@` or `firstlast@`. Restaurants do not use
person-shaped mailboxes, so guessing a pattern from a name will not work even
though we now have a verified domain. Scrape it or look it up; do not construct it.

Also worth knowing: about half the harvested addresses do not correspond to the
licence owner's name. At a small restaurant the `info@` inbox almost certainly
reaches the owner, but the copy should address the restaurant, not assume the
name on the licence is the person reading it.

### Owner-name coverage is the scarce ingredient, not venues
Swept the major metro open-data portals. Most cities publish licences without a
human owner. Verified:

| source | owner field | human-name rate |
|---|---|---|
| Chicago | separate owner table, first + last + title | **100%** |
| Cambridge MA | applicant_name | 94% |
| Prince George's County MD | owner | 100% |
| San Francisco | ownership_name | 68% |
| Washington State (liquor) | applicants | 59% |
| Texas (TABC, alcohol only) | owner | 46% |
| New Orleans | ownername | 38% |
| Oregon (OLCC) | licensee_name | 21% |
| **New York City** | **none published** | - |

New York is the largest restaurant market in the country and publishes no owner
name at all. Its licence and inspection datasets carry the business only.

### So there are two independent sub-motions, not one

| | owner-name metros | everywhere else |
|---|---|---|
| examples | Chicago, SF, New Orleans, Cambridge | New York, and most cities |
| you get | named owner + title + domain | venue + domain, no name |
| email route | scrape, then paid lookup | scrape only |
| copy | can address the person | addresses the restaurant |
| volume | smaller | much larger |

`independents.py --osm-only` runs the second mode, and falls back to it
automatically for any city with no wired owner source. Losing the name is not
fatal, because 45% of reachable addresses are role mailboxes anyway.

### The 40% scrape rate holds outside Chicago
Re-ran the free website scrape on a fresh 150-row New York sample:

| metro | prospects built | email harvested |
|---|---:|---:|
| Chicago | 883 | **44%** (measured on all 1,077 of the earlier build) |
| New York | 3,683 | **39%** (n=150) |

So roughly **40% of independent restaurants publish a reachable email**, free, and
that rate travels. Applied to the 21,543 venues counted so far, that is on the
order of **8,000 contactable independent restaurants without paying anyone**, and
the paid lookup adds ~60% of what is left where an owner name exists.

The pilot needs on the order of 3,000 contacts. This clears it several times over,
which settles the volume question that the franchise motion could not.

### Known weak spot
The San Francisco build produced only 120 prospects from ~1,400 candidate venues.
The bottleneck is the name join: SF licence `dba_name` values do not match
OpenStreetMap venue names as cleanly as Chicago's do. Chicago and New York work;
SF needs a better matcher (address-based rather than name-based) before it is
worth running. Not yet done.
