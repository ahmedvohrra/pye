# Review signal: full summary

Written 2026-10-28 as a handoff. Everything here is measured or read off the
code, not estimated.

## What this unlocks

Three sequences are fully written and have never been sent, because each one
opens by asserting something about the reader's own Google reviews:

| Sequence | Opening line |
|---|---|
| B - reviews mention the wait | "A few recent reviews on {{Restaurant}} mention the wait, not the food." |
| B - reviews mention the wait (online orders) | "...mention the wait at the counter, because online orders get made first." |
| B - reviews mention inconsistent service | "...mention inconsistent service by the staff, not the food." |
| C - reviews mention order accuracy | "...mention orders coming back wrong." |

The copy exists. The signal does not. That is the only thing blocking them.

**These claims cannot be guessed.** If we say a restaurant's reviews mention
the wait and they do not, the operator knows immediately and the email is
worse than no email.

## The script

`pipeline/review_signal.py`, already built. Reads a CSV of restaurants, scrapes
their Google reviews through Apify, and writes back a category per row.

```
python pipeline/review_signal.py in.csv --dry-run            # cost only, sends nothing
python pipeline/review_signal.py in.csv -o out.csv --yes     # the real run
```

It refuses to run without `--yes` and stops at `--max-spend` (default $5).

## What it scores, and what it deliberately does not

A complaint earns a sequence only if a kiosk honestly fixes the thing being
complained about. Four do:

- **accuracy** - the guest picks the order themselves, so the kitchen sees
  exactly what they chose
- **wait** - a second ordering point, orders taken without pulling staff
- **online_wait** - the sharper case: the app queue is starving the counter
- **staff** - the ordering step stops depending on how the shift is going

Four complaint types are **not** scored, on purpose:

- food safety / hygiene - a kiosk does not change glove use or food handling
- freshness / portions - a kitchen and inventory problem, not an ordering one
- order cancellation - a delivery-fulfilment problem
- accountability - plausible, but we had one quote and no count behind it

## Two decisions in the design worth knowing

**It reads review TEXT, not Google's topic chips.** The chips are free, which
is tempting. Measured on a real store (Jersey Mike's, Eastern Ave, Baltimore)
the chips were: cheesesteak 16, glove use 5, helpful staff 6, wait time 6,
freshness 5. Note what is missing: Google's own AI summary of that same store
says "service can be inconsistent" and a live review says "worst customer
service from the employees to the manager", yet there is **no negative-staff
chip at all**. The chips skew positive. So chips are usable for wait time and
useless for staff attitude, and we read the text.

**It scores a SHARE of reviews, never a raw count.** Three wait complaints in
500 reviews is not a wait problem. The same three in 40 reviews is. Measured
spread across four stores was 0% to 4.6%, so any fixed count would have been
wrong on all four.

Current thresholds: at least 15 reviews read, at least 2 mentions, and at
least a 3% share. `online_wait` wins on sight when present, because it is the
most specific claim we can make and its copy is materially different.

## Cost, read live from Apify today

Actor `compass~google-maps-reviews-scraper`, account tier **BRONZE**:

- **$0.00045 per review**
- $0.00005 per run

At 30 reviews per store:

| Stores | Cost |
|---:|---:|
| 100 | $1.35 |
| 300 | $4.06 |
| 905 (the whole send list) | $12.26 |

The script reads this price from the Apify API at run time rather than
trusting a hardcoded number. That guard exists because an earlier actor on
this project cost $94.50 against an assumed price.

## History

One earlier run died at $5.80 against $5 of free credit. Its output is
quarantined at `data/quarantine/review_signal_sample_PRE-FIX_donotuse.csv`
and must not be used: it predates the scoring fix.

There is currently **no usable review data on any row.**

## What a first real run should look like

Not the whole list. Reviews are only worth scraping where the result changes
what we send, so:

1. Start with ~100 stores, $1.35, chosen from rows that already have a
   sequence, so we can compare "would have got H" against "would get B or C".
2. Measure what share of stores actually produce a category. If it is low,
   these sequences are not worth running regardless of copy quality.
3. Only then decide about the rest.

## The open question nobody has answered

Even with perfect data, a cold email that opens "your reviews mention orders
coming back wrong" is telling an operator their restaurant has a public
problem. That lands as either useful or insulting depending entirely on tone,
and the current copy has never been read by Jegil.

**It needs his sign-off before it sends**, more than any other sequence,
because it is his brand making a critical observation about a stranger's
business.

## Status 2026-12-05

What the 12 Sep run actually showed, read by hand from the quarantined file:
cost 5.80 USD, reviews were read for 40 of the 120 stores, 18 were scored,
and about 6 were real complaints a kiosk fixes (a rude or impolite cashier at
Adyar Ananda Bhavan NY and SUSHI Chicago; counter waits at Ackee Bamboo LA,
Deli Board SF, 3CAT San Diego). The rest were praise ("can't wait to come
back") or table waits at sit-down restaurants, which a kiosk does not fix.
So the honest hit rate was about 15% of stores read.

Told Jègil on 2026-12-05 (he already knows the idea): the September test cost
5.80 USD, budget then moved to SpotOn/SkyTab site leads, we re-test this
weekend at no cost, about 1.35 USD per 100 restaurants at scale, and he sees
the results and the copy before anything sends.

Weekend re-test plan: about 20 counter-service restaurants from the send list,
read through Claude in Chrome (free), 1 to 3 star reviews only, and a store
counts only with 2 or more recent reviews that clearly name the counter wait,
wrong orders or rude counter staff. Store the quoted review text as evidence.
Exa coverage of Google or Yelp reviews is still unchecked.
