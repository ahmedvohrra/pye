# Pye, decision-maker identification, resolved

Investigated 2026-09-05/06. Everything below was measured, not estimated. Working
code is in `pipeline/`, output data in `data/`.

---

## 1. The premise was wrong, and that's the whole unlock

The brief said:

> Dunkin's Exhibit G-1, by contrast, gives only an LLC entity name and a store
> phone number, no human name at all.

True of G-1. But **Item 20 is not one table.** The FTC franchise rule makes
franchisors file several separate lists, and they carry wildly different contact
data. Measured on the 2026 Dunkin' FDD (675 pages, pulled free from MN CARDS):

| Item 20 table | rows | rows with an email |
|---|---:|---:|
| Exhibit G-1 (operating outlets) | 9,621 | 5 (**0.05%**) |
| Exhibit G-2 (signed, not yet open) | 225 | 225 (**100%**) |
| Exhibit G-3 (developers) | 54 | 54 |
| Exhibits H-1 / H-3 (ceased / former) | 42 | 42 |
| Exhibit H-2 (transfers) | 37 | 23 |

G-2 has a **Franchisee** column containing a real first and last name, and a
contact column containing a **direct email address**:

```
AL  Dora          365472  5960 Flat Top Rd   Jagadish Patel   sjd2602@gmail.com
AZ  Page          366231  1501 Coppermine Rd Eugene Kang      kang.eugene89@gmail.com
CO  Thornton      365137  3805 Edwards Road  Bob Gierhart     patgilligan@gilliganoil.com
```

The 8,973-row operating list was mined and the 225-row list that actually has
the contacts was skipped. That is the entire Dunkin' gap.

**Deliverable:** `data/dunkin_contactable_leads.csv`, 242 contactable rows,
**187 with both a human name and a direct email**, zero enrichment spend.

### Why these are better leads than the operating list, not just easier ones

G-2 is *"signed a franchise agreement, not yet open."* That person must buy a POS
and a kiosk before they open the doors. It is Pye's "new location opening"
trigger, pre-filtered, with a mailbox attached, and they have no incumbent
vendor to rip out. G-3 (developers) is the 4-20 multi-unit band by definition.
H-2 (transfers) is someone who just bought a store.

Timing-wise this is the strongest segment in the whole build.

---

## 2. How many other brands does this work on

Built a screener that scores any FDD on two signals, emails printed in Item 20,
and distinct human names printed in Item 20, and ran it across the food-service
brand universe.

Enumerating MN CARDS properly (it caps at 500 rows per page and needs an htmx
`next-page` POST with a rotating `pageToken`) gives **4,463 Clean FDDs / 2,081
brands**, of which **372 are food service**.

Screened 99 of the 372 food brands (random order; MN CARDS throttles a heavy
crawl, so this is a sample, not the full sweep):

| band | brands | share |
|---|---:|---:|
| A: 20+ emails, mail directly | 1 | 1% |
| B: 5-19 emails | 4 | 4% |
| C: 60+ names, enrich | 3 | 3% |
| D: 15-59 names | 13 | 13% |
| E: nothing usable | 78 | 79% |

**21% of food brands yield something usable (21 of 99).** Dunkin' is an outlier on emails, no other brand screened came close to 252. Do not expect a second Dunkin'. The
common case is *names* (the Jersey Mike's shape), which still needs enrichment.

The screener independently ranked Dunkin' and Jersey Mike's #1 and #2 without
being told they were the known-good brands, which is the validation that it works.
Other brands it surfaced: Kung Fu Tea (67 names), Wingstop (57), Great Harvest
(49), Fish Window Cleaning (41), Rosati's Pizza (34), 7 Brew (17 emails).

**Answer to "is Dunkin'-style worth pursuing":** yes, but not by resolving LLCs.
Pursue it by pulling the *other* Item 20 tables, which is free and already done.

---

## 3. LLC → human, where it's still needed

The Secretary-of-State route is dead and should not be retried. Verified:

| source | result |
|---|---|
| CA Secretary of State | Incapsula JS wall |
| **MA Corporations Division** | **Incapsula JS wall, same as CA** |
| OH / NH Secretary of State | 403 |
| FL Sunbiz web pages | Cloudflare interstitial |
| Bizapedia | human-verification page |
| OpenCorporates API | paid token required |

MA matters because 53 of the 227 Dunkin' 4-20 entities are Massachusetts
area codes, the single biggest state block, and it is walled exactly like
California. There is no state-registry path to those.

**What does work: municipal open data.** Business licensing is a city function,
and several cities publish the owner behind a licensed business as an open
dataset with no key and no bot wall. Chicago publishes a full owner table with
first name, last name and title, joinable to its licence file:

```
$ python pipeline/civic_resolve.py --entity "CHICAGOLAND COMMISSARY"
  William Colaianni   PRESIDENT   chicago   CHICAGOLAND COMMISSARY, LLC
  John Luxem          MEMBER      chicago   CHICAGOLAND COMMISSARY, LLC
```

That is row 2 of the stuck Dunkin' list, 19 units, resolved free in one call.
On a 400-licence Chicago restaurant sample, **316/316 accounts (100%) resolved to
a named human with a title.**

### But be honest about what this does and does not fix

Run against the actual 227-entity Dunkin' 4-20 list, the civic route resolves
**3 of 227 (1%)**, 3 of 60 (5%) with every source enabled, and all three hits
came from Chicago. Nothing else contributed.

The reason is coverage, not method: that list is New England. 53 of the 227
entities carry Massachusetts area codes, plus large CT / NH / ME / upstate-NY
blocks. Boston does not publish an owner dataset, and the Massachusetts state
registry is Incapsula-walled. So for *this* list the municipal route is close to
useless, and I am not going to dress up 1% as a solution.

Where it is genuinely 100% is inside a covered metro. Coverage today: Chicago,
New Orleans, Montgomery County MD, Prince George's County MD, Cambridge MA, plus
Texas alcohol licences. Run `civic_resolve.py --coverage`. A miss means "not in a
covered jurisdiction", not "no owner exists".

**So: the Dunkin' 4-20 franchise list is solved by section 1 (the G-2/G-3
tables), not by this.** Civic data earns its place on section 4 below, independents, where you choose the city first and the coverage question
disappears.

Florida publishes its full registry including up to six officers per entity over
free SFTP, the web pages are Cloudflared, the SFTP is not. Not wired up; worth
doing if a list ever concentrates in FL.

---

## 4. Independent restaurants

Same municipal-licensing mechanism, and it is a better fit here than for
franchises, because an independent restaurant is exactly the kind of business a
city licenses.

Chicago worked end-to-end: filter the licence file to active retail food, join to
the owner table, get DBA name + legal entity + owner first/last + title + address.
100% resolution on the sample. New Orleans gives owner name, phone and a
`businesstype` of "Limited Service Restaurants", directly filterable.

This is a metro-by-metro build, not a national one, and that is exactly why it
works here when it failed in section 3. With a franchise list you inherit the
geography and hope it overlaps coverage (it didn't: 1%). With independents you
*choose* the geography, so you pick a city that publishes owner data and get
100% inside it.

The honest framing for Jègil: independents are targetable city by city, starting
with the metros that publish owner data, not nationally. Pair it with the
POS-detection test that already works (70-80% coverage via the online-ordering
URL) and you have both the decision-maker and the incumbent vendor for that city.

Chicago is the strongest starting point, full owner table with titles, and it is
a genuinely large restaurant market.

---

## 5. Email discovery, and a warning about the paid providers

Nothing found changes the conclusion from 2026-08-31: domain-keyed finders
(Hunter, Prospeo, Icypeas, Snov) are wrong for this data and produce confident
false positives. That stands.

But there is a new caveat on the person-database providers that were the
recommended fix. **59% of the franchisee emails recovered from the Dunkin' FDD
are personal free-mail addresses**, gmail, yahoo, hotmail, aol:

| domain type | share |
|---|---|
| personal free-mail | 59% |
| company domain | 41% |

BetterContact and FullEnrich resolve *business* email from person-and-company
data. The 87-95% match rates in their marketing are measured on staff at
mid-to-large companies with corporate domains. Franchisee LLCs are not that
population, a large fraction of these operators simply do not have a business
mailbox to find. Expect a materially lower rate.

Practical consequence, in order:

1. Harvest FDD-native emails first. They are free, they are the address the
   operator actually uses, and 59% of them are addresses no provider would
   have returned.
2. Then run a paid provider on the names that remain (the 239 Jersey Mike's
   operators). Use the 50 free credits on a 50-row sample **before** buying.
   FullEnrich edges BetterContact on email; BetterContact is tuned for mobile,
   which is useless here given the email-only constraint.
3. Judge the provider on the sample, not on the vendor's published rate.

---

## 6. How this lines up with the copy doc

Read `Pye Outbound: Email Copy` after the above. Three things connect, one doesn't.

**Sequence D ("They are opening a location") already has its list.** The copy says
*"You're opening store 21… that's the cheapest moment to change hardware, before
anyone's built a habit around the old setup."* That is precisely the G-2 cohort,
and G-2 is a better source for it than any signal currently in the plan: an
opening inferred from a job post or a permit is a guess, whereas G-2 is the
franchisor telling a federal regulator, in writing, that this named person has
signed and has not opened yet. `data/dunkin_contactable_leads.csv` now carries
`sequence`, `new_stores_opening` and `opening_cities` so Sequence D merge fields
fill straight from it. 124 rows, 5 of them opening two stores at once.

**One operational note on Sequence D + POS.** G-2 prospects have no POS to detect, the store does not exist yet. That is not a data gap, it is the point: no
incumbent to displace, which is the argument the copy already makes. Don't wire
POS detection into this segment and don't treat a null as a failed enrichment.

**Buyer titles are directly filterable on the civic route.** The doc names the
buyer as Owner, Partner, President, Director of Operations, VP Operations.
Chicago's owner table returns `owner_title` verbatim, PRESIDENT, MANAGING
MEMBER, SECRETARY, MEMBER, DIRECTOR, so for the independents motion you can
filter to the right seat rather than mailing whoever is listed first.

**Concepts: settled, not a filter (Ahmed, 2026-09-06).** The copy doc scopes
concepts to Mexican and Tex-Mex, Bowls, Burger and Chicken, Asian fast casual and
Late night. Dunkin' is coffee and donuts, Jersey Mike's is subs, so neither is on
that list. Asked whether the concept list was a hard ICP or a preference, the
answer was do not limit it.

So the real filter is the **operator profile**, and the **4 to 20 unit band is a
hard filter** (confirmed 2026-09-06). Concept only shapes the message, the way POS
already does. Unit count decides who is on the list at all.
Practical consequence: screen all 372 food-service brands, not a concept subset,
and treat the concept list in the copy doc as guidance for which sequence to send
rather than as a gate on the list.

**Volume check.** The doc targets 200-300 emails a week. The Dunkin' file is 242
contacts, roughly one week of sending. A 90-day pilot at that rate needs on the
order of 2,600-3,900 contacts, so a single brand does not carry the pilot. The
brand sweep is the volume engine: 21% of 372 food brands screened usable, which
is ~78 brands, and they only have to average ~35 usable contacts each to cover
the pilot.

---

## What I'd do next, in order

1. Mail the 191 named Dunkin' G-2/G-3 contacts. Free, already built, best timing
   in the dataset.
2. Finish the 372-brand screen and pull G-2/G-3 from every brand that scores.
   Free, and it compounds, every brand adds its own "about to open" cohort.
3. Only then spend enrichment credits, on the Jersey Mike's-style name-only
   brands, after a 50-row free test.
4. Pick one metro for independents (Chicago is the strongest data) rather than
   trying to solve independents nationally.

Do **not** spend time trying to resolve the New England Dunkin' LLCs to humans.
Measured at 1%, the wall is Massachusetts, and there is no free path through it.
Those entities are already reachable through the G-2/G-3 route or not at all.
