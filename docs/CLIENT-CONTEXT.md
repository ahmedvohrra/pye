# What Jègil has actually sent us, verbatim

Saved 2026-09-12. This file is the record of what the client supplied, in his
own words, so nobody has to reconstruct it from a chat thread later. Where it
contradicts our own build, the contradiction is flagged rather than smoothed
over.

---

## 1. Pye customer ICP (Jègil, email, 2026-09-02)

> **Business Match Criteria**
> - 3-15 Locations
> - $360,000-$6million annual revenue
> - Counter Service Ordering
> - Peak Hours Congestion at Register
> - Labor Challenges
> - SkyTab or other compatible POS
> - Decision Makers
>
> **QSR Types**
> - Mexican/Tex Mex
> - Bowls
> - Burger/Chicken
> - Asian Fast Casual
> - Late Night Concepts 24 hour operations

### The band: 3-15 vs our 4-20, and why it is minor

Our lists are built on **4 to 20** (hard-coded in `fdd_operators.py`). Jègil's
criteria say **3 to 15**. The bands overlap on 4-15, which is the bulk of both.

Measured on the Jersey Mike's operator file: 233 operators, of which **14 (6%)
sit at 16-20**, outside his stated band. Mailing those is not really an error --
a 17-unit counter-service operator has the same pain as a 14-unit one and Jègil
would take that meeting.

The side worth acting on is the other end. **3-unit operators were never
extracted**, so that loss does not show up anywhere in our data. Franchise
operator counts skew small, so the 3-unit band is plausibly larger than the
16-20 band we over-included. Re-running the filter at `--min-units 3` costs
nothing and adds volume.

Treat this as a volume opportunity, not a correctness problem.

### Note on SkyTab

Jègil names **SkyTab** specifically rather than saying "any POS". SkyTab is
already in `pos_detect.py` as a high-confidence vendor. Worth asking whether
SkyTab is a partnership/integration priority, because if it is, SkyTab-detected
rows should be ranked above Toast rows rather than the other way round. Right
now the send list is Toast-heavy (582 of 533+ POS rows) purely because Toast has
the biggest market share, not because anyone decided that.

### Note on concepts

The QSR type list matches what is in the copy doc. Previously settled (2026-09-06)
that concept **shapes the message, it does not gate the list**. That decision
stands unless Jègil says otherwise, but note his email presents it as criteria,
not preference, so it is worth one explicit confirmation.

---

## 2. There is a second contractor on lead lists

Email chain: Littrell Mejares -> Jègil, forwarded to Ahmed 2026-09-03.

> Here's the updated record of all the projects you gave.
>
> **First Project (Brizo):** 517 leads reviewed, the rest are marked yellow for trash.
>
> **Second Project (Decision Maker List):** batch 1 and 2. Batch 1: 2,301 leads
> reviewed. Batch 2: 1,455 leads reviewed.

| Project | Sheet ID | Volume |
|---|---|---|
| Brizo | `1566hC_DW8DYBuEkwtvjVPOFBiyikm2glO1qgM3oP6lg` | 517 reviewed, rest marked trash |
| Decision Maker List | `1zSkTxKjw_XbxpWTbNbO3MQMN8XapDLute17ymrtfUHk` | 2,301 + 1,455 reviewed |

**Why this matters:** that is ~3,750 manually reviewed leads sitting in a sheet,
against our 1,239 send-ready rows built from scratch. Nobody has checked whether
these overlap, whether Littrell's rows carry emails, or whether the two lists are
being built to the same criteria (his may well be on the 3-15 band, since that is
what Jègil circulated). Before building more list volume, read these two sheets.
Duplicating a contractor Jègil is already paying is the worst outcome here.

---

## 3. Landing page

<https://mypyepos.com/restaurant-growth-platform/>

Already audited for USPs. The notable gap found: the page never mentions that
the hardware is free, which is the strongest part of the offer and the thing our
copy leads on.

---

## 4. The Tommy Rashford review, and why it is still not proof

Jègil sent a screenshot of a 5-star Google review on Pye's own business profile:

> "Great self-ordering kiosk system! Rodrigo a[nd] team, PYE Kiosk is
> user-friendly, modern, an[d] makes the ordering process much easier for
> customers. The interface is clean and easy t[o] navigate, and customers can
> customize their orders before checking out. It has helped cr[eate a] smoother
> and more convenient experience [for] both our customers and our restaurant
> staff. Overall, we're very happy with the system a[nd] would recommend PYE to
> other restaurants looking to improve their self-ordering experience."
> -- Tommy Rashford, 9 reviews, 5 stars

It is genuine and it is positive. It is still not usable as the proof point the
copy needs, for four reasons:

1. **No restaurant named.** We cannot write "a 12-unit operator in Texas" from it.
2. **No before/after.** "Smoother experience" is not a change we can quantify.
3. **No number.** The `[TK]` slots need labour hours, throughput, ticket lift or
   payback months. This supplies none.
4. **Wrong altitude.** It reads as a software review, not an operator telling
   another operator what changed in their P&L.

What to ask for instead: one customer, by name, with what the problem was before,
what changed, and over how long. One sentence of that beats this whole paragraph.
The ask is still open.

---

## 5. Open questions this raises

- Is the band 3-15 or 4-20? (his email says 3-15; every list we built says 4-20)
- Is SkyTab a ranking priority over Toast?
- Do Littrell's two sheets overlap our 1,239 rows, and do his rows carry emails?
- Is the concept list a gate or just guidance? (we assumed guidance)
