# Doc edits, ready to paste

Nine edits. Six can go in now. Three are blocked on Jègil and are marked.

---

## EDIT 1 — Section 1 table, add a Territory row

Add one row at the bottom of the table.

| | |
|---|---|
| **Territory** | Chicago, New York, major California cities, Birmingham AL. Install anywhere in the US and Canada. |

---

## EDIT 2 — Section 1 table, the Concepts row

It currently reads as a filter. It is not one, and it now contradicts section 2.
Replace the right-hand cell with:

> Mexican and Tex-Mex, Bowls, Burger and Chicken, Asian fast casual, Late night. Concept shapes the message, it does not shrink the list.

---

## EDIT 3 — Sequence E, replace the whole section

Jègil's cash point, tightened so a Toast operator cannot knock it down.

What Toast actually does: the kiosk can be set to offer cash, but the guest picks
"Pay with cash", prints a receipt, and takes it to the cashier. It takes the
order, not the money. So the claim is not "Toast can't do cash". It is that their
cash guests still end up in the queue.

**E. We can see their POS**

**Touch 1.** Subject: your Toast setup

Hi Lee,

You're running Toast in Plano.

A kiosk on Toast takes cards. Cash guests still get sent to the counter to pay, so the queue you were trying to remove is still there at the busiest hour.

Pye's kiosk takes the notes and gives the change, and it feeds straight into Toast. You don't pay for the hardware. We do.

Roughly what share of your walk-in orders are cash?

**Touch 2.**

Hi Lee,

Cash guests are the ones you can least afford to queue. They tend to arrive at peak, and they are the first to walk when the line is long.

Pye takes cash and card at the kiosk, so nobody has to reach the counter to pay.

Want me to show how it sits alongside Toast?

**Touch 3.**

Hi Lee,

You don't replace Toast. Pye runs on top of it, so your menu, reporting and back office stay where they are.

It also fits where you have room. Wall, countertop or free standing, on a curved touchscreen you can colour to match the brand.

Worth fifteen minutes?

**Touch 4.**

I'll leave it here, Lee. If cash at the counter ever becomes the bottleneck, reply and I'll pick it back up.

---

## EDIT 4 — Sequence A, replace Touch 1

The ROI Jègil asked for, built so a prospect cannot knock it down either. Every
"kiosks cut labour 30%" figure online is a kiosk vendor's own marketing. This
claims no saving at all. It asks how little the kiosk has to save to pay for
itself, which needs only a published wage and Pye's price.

`[PRICE]` and `[X]` are the only gaps. Once Jègil gives the monthly price, `[X]`
comes straight out of `roi_model.py`.

**Touch 1.** Subject: counter roles in Los Angeles

Hi Sara,

You have counter roles open.

Before you fill them, the maths is worth a minute. A counter hour in Los Angeles runs about $20.70 fully loaded on the city minimum. A Pye kiosk is [PRICE] a month, so it covers itself if it takes [X] minutes a day off the counter.

You don't pay for the hardware. We do.

Is staffing the pinch right now, or is it something else?

**Break-even at $299 a month, for reference:**

| Market | Wage basis | Minutes a day |
|---|---|---|
| California fast food, 60+ unit chains | $20.00, AB 1228 | 25 |
| San Francisco | $18.67 | 27 |
| Los Angeles | $17.24 | 29 |
| Chicago | $17.05 | 29 |

---

## EDIT 5 — Sequence A, Touch 3

Currently opens "Twenty stores is a lot of schedules to track by hand." We do not
hold a store count for anyone on the list, so that line cannot be filled.
Replace with:

> Hi Sara,
>
> The reason I lead with minutes rather than a percentage is that every kiosk company quotes a labour saving and none of them will show you the study.
>
> [X] minutes a day is small enough that you can judge it against a normal lunch rush yourself.
>
> Want to see what that looks like across your locations?

---

## EDIT 6 — Sequence C, Touch 3

Currently opens "Twelve stores is a lot of tickets to check by hand." Same
problem. Replace with:

> Hi Jason,
>
> Checking tickets by hand only tells you it happened, not where.
>
> Pye tracks remakes by location, so you can see which counter this is actually coming from instead of guessing from reviews.
>
> Want that broken out?

---

## EDIT 7 — Sequence D, remove "store 21"

It appears four times and assumes a large multi-unit operator. The actual people
on this list are opening their first or second location: 114 are opening one, 10
are opening two. Nobody is opening a 21st.

| Currently | Replace with |
|---|---|
| Subject: opening store 21 | Subject: your new location |
| You're opening store 21. | You're opening a new location. |
| Store 21 hasn't opened yet, so none of that applies. | It hasn't opened yet, so none of that applies. |
| Store 21 starts clean instead of stitched together. | The new one starts clean instead of stitched together. |
| ...before store 21 opens... | ...before the new one opens... |

---

## EDIT 8 — New section, the flow

Jègil asked for this directly. Paste the contents of `pye-flow-onepager.md` as a
new section after section 2.

---

## EDIT 9 — BLOCKED, sequence B

Jègil wants a scenario showing how Pye improved a restaurant's reviews. We do not
have one and should not invent it. Leave sequence B untouched until he sends a
real example: which customer, what the complaint was, what changed, over what
period.

---

## Also still blocked

- **Pye's monthly price.** Without it, `[PRICE]` and `[X]` in edits 4 and 5 stay
  open and sequence A cannot send.
- **The 80 percent figure.** Jègil quoted it but we do not know its source. It is
  deliberately absent from edit 3. A prospect who challenges a number we cannot
  back costs more than the number gains.
