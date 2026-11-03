# Should the send list carry a control group?

**Decision: no, not at this volume. Track reply rate by sequence instead.**
Written 2026-09-12. Revisit once total sends pass ~5,000.

## The question

Every row in the send list is signal-triggered: we only write to a restaurant
when we can see something specific about it (their POS, their marketplace, their
ordering software, a new location). That means the claim "signals beat generic
copy" is currently an assumption, not a measurement. A control group of generic
copy would test it.

## Why it does not work yet

Splitting the list in half gives **774 sends per arm**. Here is what that buys,
at 80% power and 5% significance:

| If generic replies at | And signal replies at | Sends needed per arm |
|---|---|---:|
| 1% | 1.5% | 7,750 |
| 1% | 2% | 2,319 |
| 1% | 3% | 769 |
| 2% | 3% | 3,826 |
| 2% | 4% | 1,141 |
| 2% | 6% | 376 |
| 3% | 4.5% | 2,518 |
| 3% | 6% | 749 |

774 per arm can only detect a signal that **triples** reply rate. A signal that
lifts replies by half, which is a good and realistic result, needs three to ten
times the volume we have.

So a 50/50 split would spend half the list on an experiment that cannot answer
its own question. The likely outcome is not "no effect" but "no conclusion", and
a no-conclusion result reads like a failure to whoever is paying.

## What we do instead

1. **Reply rate by sequence, from day one.** This is free: every row already
   carries its sequence, so the send tool's reply data segments itself. It does
   not prove signal-versus-generic, but it does rank the signals against each
   other, which is the more actionable question. If F replies at a third of E,
   that changes what we build next regardless of what generic would have done.
2. **Revisit the holdout at ~5,000 cumulative sends.** At that point a 250-row
   generic arm is affordable and, against a 4,750-row signal arm, is powered for
   the 2x case.

## The honest caveat

Per-sequence reply rates are confounded: the sequences also differ by segment,
city and data source, so a difference between E and F is not purely a difference
between the two arguments. That is acceptable for prioritising work. It is not
acceptable as proof to a client, and should not be presented as proof.
