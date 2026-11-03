# The no-name variant, and why it is needed

Of 1,239 send-ready rows, only 345 carry a first name. The other 894 do not, and
no amount of further work will fix most of them.

The reason is structural. Chicago publishes a business owner table, so every
Chicago row has a named owner with a title. New York, Los Angeles, San Francisco,
San Diego, San Jose, Oakland, Sacramento, Fresno, Long Beach and Birmingham
publish no equivalent. I checked the state liquor authority, the city licence
registers and the county health permits for those markets: all of them name the
company, none of them name the human.

So "Hi Sara," cannot be the only opening we have. Roughly seven in ten emails
would go out with a broken merge field, which is worse than no greeting at all.

There is also a second reason not to force a name: 572 of these are role
addresses, `info@`, `catering@`, `hello@`. Nobody is called Info. Greeting a
shared inbox by a personal name reads as a mailmerge the moment it lands.

---

## The rule

| Row has | Opening |
|---|---|
| A first name from city records or the FDD | `Hi [First],` |
| A first name recovered from their own address | `Hi [First],` |
| No name, personal address | no greeting, open on the observation |
| No name, role address | no greeting, open on the observation |

Dropping the greeting is not a compromise here. Cold email that opens on a
specific observation about the reader's own business outperforms one that opens
with a greeting and then gets specific. The observation is the hook.

---

## E, no-name variant

**Touch 1.** Subject: your Toast setup

You're running Toast at [Restaurant].

A kiosk on Toast takes cards. Cash guests still get sent to the counter to pay, so the queue you were trying to remove is still there at the busiest hour.

Pye's kiosk takes the notes and gives the change, and it feeds straight into Toast. You don't pay for the hardware. We do.

Roughly what share of your walk-in orders are cash?

**Touch 2.**

Cash guests are the ones you can least afford to queue. They tend to arrive at peak, and they are the first to walk when the line is long.

Pye takes cash and card at the kiosk, so nobody has to reach the counter to pay.

Want me to show how it sits alongside Toast?

**Touch 3.**

You don't replace Toast. Pye runs on top of it, so your menu, reporting and back office stay where they are.

It also fits where you have room. Wall, countertop or free standing, on a curved touchscreen you can colour to match the brand.

Worth fifteen minutes?

**Touch 4.**

I'll leave it here. If cash at the counter ever becomes the bottleneck, reply and I'll pick it back up.

---

## D, no-name variant

Only four of the 119 opening-a-location rows lack a name, so this one is a
fallback rather than the main path.

**Touch 1.** Subject: your new location

You're opening a new location.

That's the cheapest moment to change hardware, before anyone's built a habit around the old setup. A kiosk goes in from day one. You don't pay for the hardware. We do.

Is the counter layout still open, or already drawn?

---

## What this needs in the sending tool

Two variants of each sequence, chosen by whether `first_name` is filled. Smartlead
handles this with a conditional block, or as two separate campaigns fed from the
same list split on that column. The split is already in `sendlist.csv` as
`name_source`: `civic`, `fdd`, `email`, or empty.

Do not fall back to "Hi there," or "Hi [Restaurant] team,". Both read worse than
simply starting.
