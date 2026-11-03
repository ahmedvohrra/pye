# Plan after the first send

Written 2026-10-13, the evening of the first live window. Everything here
rests on what today actually measured, not on what we expected.

## What today proved

| | result |
|---|---|
| emails sent | 73 |
| bounced | 3, **all three catch-all**, none of the 49 `ok` |
| unsubscribes, complaints, angry replies | 0 |
| replies | 1, useful: two new names at French Truck Coffee |
| the bug it caught | follow-up spacing off by one step, 65 leads double-mailed |

Keeping today to 73 is the only reason the spacing bug cost 65 people instead
of 1,196. That is the argument for every staged step below.

## The decision that matters most: catch-all

Today's bounces were not random. Every one came from the bucket a verifier
cannot check, and the clean bucket produced none.

- `catch_all`: 3 bounced of 24 = **12.5%**
- `ok`: 0 bounced of 49 = **0.0%**

The whole send-ready list is **1,196**, split **787 `ok` / 409 `catch_all`**
(34.2% catch-all). Carrying today's rate across the rest predicts about **51
bounces, roughly 4.3% overall**.

That is too high to send into. Common guidance is to hold bounces under 2 to
3% and treat 5% as the point where mailbox providers start acting, and these
nine mailboxes only came out of warmup about three weeks ago, so they have no
reputation history to absorb it.

**Recommendation: send the 787 `ok` first and hold the 409 `catch_all`.**
On the `ok` list alone the expected bounce rate is near zero. The catch-all
409 then go later, in small batches, once the domains have a sending history,
and we watch each batch's bounce rate before releasing the next. Catch-all
does not mean dead: 21 of today's 24 were fine. It means unknowable in
advance, which is exactly what a small batch settles and a big one does not.

Catch-all is not spread evenly, so this changes the sequences unequally:

| sequence | leads | catch-all | |
|---|---|---|---|
| D opening a location | 203 | 42 | 20.7% |
| E we can see their POS | 399 | 156 | 39.1% |
| G they pay for their own ordering | 119 | 40 | 33.6% |
| H they run several locations | 475 | 171 | 36.0% |

## Order of work

**Tonight, mine**
1. Last step's delay off 0 and onto 7 across all eight campaigns, then the
   same byte-for-byte copy comparison against a fresh backup. *(running)*
2. Confirm the test campaign sent touch 1 and that **touch 2 does not arrive
   today**. Nothing activates until this passes.
3. Rebuild, to fold in the two French Truck referrals and block Geoffrey.
4. Reconcile Instantly against the rebuilt master: no extra, missing,
   misplaced or duplicated lead.

**Tomorrow, before anything is activated**
5. Re-read bounces, unsubscribes and complaints. Tonight's zeros are four
   hours old, not final.
6. Split the list on verification and activate the `ok` side only.
7. Ramp rather than open the tap. Capacity is 270 a day (9 mailboxes x 30),
   and today was 73. Suggested: about 150 Wednesday, 250 Thursday, then full
   rate, holding at any step where bounces pass 2%.

**Ahmed's calls**
8. The 65 who were double-mailed. They are still at status 1, so resuming
   sends them touch 3. Recommendation: hold them out of the follow-ups. They
   have had two emails already and a third on the corrected schedule is a
   third contact inside a week.
9. Send Jègil the message in `docs/drafts/`.
10. The "expired" notice in the Instantly UI. The API shows
    `plan_id_bundle: pid_bundle_scale_v2` and no expiry field, and today's
    73 went out, so nothing in the API says the plan is dead. If it is a
    billing notice, everything below it is moot until it is cleared.

## Still blocked on Jègil, all open since September

- Sign-off on the four sequences. He approved one email on 11 October; the
  copy has moved since.
- Who answers replies. The forwarder now emails him every reply, which makes
  the question answerable rather than theoretical.
- Cold Stone: is Pye an approved vendor? 165 franchisees are held.

## After that

- **Sequence A, the cashier-hiring signal.** Planned in
  `docs/SEQUENCE-A-PLAN.md`, waiting on Ahmed to run the Apify actor himself.
- **Referrals.** `data/referrals.csv` now exists and the first two entries
  came from a reply within hours of the first send. Expect more; the pipeline
  handles them without research, inheriting the company's verified data.
- **Cold Stone copy.** Deliberately unwritten. Writing it before Jègil
  answers would invent an offer their agreement may not permit.
