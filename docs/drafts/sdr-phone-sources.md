# Finding owner phone numbers for Jegil's SDRs

Draft, 2026-11-28. Research only. Nothing bought, nothing run.

## The problem

The first 200 SDR numbers were store lines from restaurant websites. Calls hit
gatekeepers and IVR menus (Wilson and Karl, 23 Nov). Of 23 calls logged in
HubSpot, 5 got a decision maker's name and 0 reached one. To reach owners we
need their direct line or mobile, not the store's number.

## The options, cheapest first

| # | Source | Cost per owner number | Fits our leads? | Notes |
|---|---|---|---|---|
| 1 | **Mobiles we already have** from past Apify Leads Finder runs (build/*.json, `mobile_number`) | **$0** (already paid) | 972 US restaurant owners/execs, 346 companies. 290 at companies under 500 staff | Never used because of the old phone rule. Only 39 overlap the master |
| 2 | **Apify Leads Finder**, new runs on our multi-unit domains | about **$0.01** per mobile (price on 2026-11-17: $0.002 a lead + $0.02 a run; 24% of people came back with a mobile) | Yes: takes a company domain, which is what we have | Re-read the live price before any run |
| 3 | **Apollo** (Jegil's account, Chrome extension) | 8 credits per phone, no charge if not found | Yes: name + domain | 598 credits left until 9 Jan 2027, so about 74 phones |
| 4 | **FullEnrich** (waterfall of ~15 vendors) | $0.35 to $0.58 per mobile found | Yes: name + domain, no LinkedIn needed | 50 free credits = about 5 test numbers |
| 5 | **Prospeo** mobile finder on Apify | $0.10 per number found + $19/mo | Partly: LinkedIn-led | Top benchmark score, but on sales contacts |
| 6 | LeadMagic, Kaspr, Wiza | $0.04 to $0.49 | Poor: need a LinkedIn URL, most restaurant owners have none | Skip |
| 7 | Lusha, RocketReach, Cognism, Seamless, Clay | $0.44 to $1.75 | Mixed | Poor value at our size |
| 8 | **Public records** (Chicago Business Owners, SF Registered Businesses, CA ABC, Texas TABC, Colorado liquor) | Free | Gives the **owner's name**, never their phone | Texas TABC has a phone column but all 129,075 rows are empty |

No vendor has published hit rates for restaurant owners. Every benchmark used
sales and tech contacts. The one restaurant figure found (DataLane, unconfirmed)
puts owner mobile coverage for independents at 10 to 20%. Expect far below the
80 to 98% vendors advertise.

## Free things that raise connect rates today

- Call warm leads first: anyone who replied to an email (Ciaran at Kettle gave
  his own number). They expect the call.
- Ask for the owner by first name. Public records (Chicago, SF, CA ABC, TABC)
  give the name for free.
- For 3+ unit groups, call the office line, not a store.
- Call 2 to 4pm local, between lunch and dinner. Avoid Mon and Tue.
- Send an email the same day as each call, and leave a short live voicemail
  pointing to it.

## Legal minimum before dialing mobiles

Research, not legal advice. A US TCPA lawyer should check before scaling.

- Dial by hand, one number at a time. No power dialer, no recorded or AI
  voice, no ringless voicemail.
- Scrub against the National Do Not Call Registry every 31 days (first 5 area
  codes free, then $85 each). Scrub Indiana's own list too.
- Keep an internal do-not-call list. Honour requests within 10 business days.
- Call 8am to 8pm in the lead's local time. At most 3 attempts per number a day
  (Florida, Oklahoma, Maryland).
- Show a real US callback number. Say name and Pye in the first 30 seconds.
- Texas is highest risk (SB 140, Sept 2025, plus registration). Skip Texas
  mobiles until a lawyer says otherwise. Maryland and Oklahoma are next.
- No texting until A2P 10DLC registration is done.

## Rule conflict to settle

CLAUDE.md still says SDR phones come only from the restaurant's own website,
never from paid tools, never personal mobiles. Ahmed allowed Apollo phones on
25 Nov (memory note), but CLAUDE.md was not changed. Options 1 to 5 all need
that rule rewritten first.

## Recommended test

1. Take the 290 owner mobiles we already hold at companies under 500 staff.
   Keep only counter-service brands, remove anyone in HubSpot past "lead" stage,
   skip Texas. Give 50 to the SDRs. Cost: $0.
2. In parallel, run Apollo on the 20 counter-service groups already picked
   (build/apollo_phone_test_30.csv). Cost: at most 160 credits.
3. SDRs log in HubSpot: reached owner, gatekeeper, IVR, wrong number.
4. After a week, compare with the store-line batch. If owner numbers connect
   clearly better, buy more through Leads Finder (option 2), the cheapest
   paid source that fits our data.

## Sources

Vendor prices from each vendor's pricing page, read 2026-11-28; benchmark from
coldiq.com/benchmarks/leaderboard. Public data from data.texas.gov,
data.cityofchicago.org, data.sf.gov, data.ny.gov, abc.ca.gov. Legal from
47 CFR 64.1200, FTC DNC Q&A, and law-firm summaries (Orrick, Goodwin, DWT,
Hogan Lovells, Duane Morris).
