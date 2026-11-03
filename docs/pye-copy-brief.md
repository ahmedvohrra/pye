# Pye outbound copy brief

Paste everything between `<pye_outbound_brief>` and `</examples>` at the top of the
prompt, then state the task underneath. Long context first, task last.

Last updated 2026-09-02. Proof points are unfilled.

---

<pye_outbound_brief>

WHAT PYE SELLS
Self-ordering kiosks, POS, and card processing for US restaurants and convenience
stores. Sold to independent restaurants and to franchise operators running 4 to 20
locations.

WHO I AM WRITING TO

Segment A, multi-unit franchise operator. Runs 4 to 20 units of a national brand.
Registers roughly one LLC per store. Does not control the menu or the pricing, so
labor and hardware are the levers they actually own. Not a technology buyer. Judges
everything on payback period and on whether it survives Saturday lunch. Has been
sold a POS before and did not enjoy it.

Segment B, independent restaurant owner. Often working in the store. Feels counter
staffing directly, in their own week. Reads their own Google reviews. Buys on gut
and on what the place down the road is doing.

WHAT ACTUALLY HURTS THEM
- Counter labor: cost, turnover, and not being able to hire at all
- Peak throughput. The line at noon is the whole problem
- Wait-time complaints showing up in reviews
- Card processing fees they do not fully understand
- Being locked into a POS contract they regret

WHAT PYE IS  (verified 2026-09-13, read this before any POS line)
Pye is a self-ordering kiosk that INTEGRATES with the POS the restaurant already
runs. It does not replace the POS. Evidence: Pye is in Shift4's SkyTab
Marketplace, Shift4 publishes a Pye install guide, and mypyepos.com lists Toast,
Square, Clover, SkyTab, SpotOn and others as integrations. No up-front hardware
cost (subscription).

So the pitch is "keep your POS, add a kiosk".

CONFIRMED BY JEGIL 2026-09-13, quote it in substance: "Pye kiosks integrate to
their existing POS so no need to change their operation. Back of the house
remains the same while Pye automates the front of the house customer walk-in
orders." Safe copy lines: the kitchen doesn't change; Pye takes the walk-in
order at the front and passes it to the POS they already use. Never write copy that implies
switching POS, comparing contracts, or ripping anything out. The integration
mechanics (menu sync, how orders post) are not published, so do not describe
them either.

Pye's own published claim, if Jegil approves using it: "increases your order
size by 20% or more, reducing wait times by up to five minutes per order". It is
vendor marketing, not a customer proof point, so it does not fill a [TK] slot.

VOICE REFERENCE AND LINKS  (2026-09-13)
Ahmed's Google Doc "Pye Outbound: Email Copy" is the voice reference; section E
there is the approved POS pitch (cash guests; "You don't replace Toast, Pye runs
on top of it"). Pye kiosks accept cash (notes in, change out), which is the
concrete difference from a card-only kiosk.

Landing page: https://lp.mypyepos.com/quick-service-restaurant/ ("The New
Standard in Quick-service Restaurants", mentions POS integration and cash). It
goes in touch 3, never touch 1: links in a first cold email hurt deliverability.

TRIGGERS WE TARGET ON  (updated 2026-09-12)
- A (hiring)      counter roles open now, from a dated posting
- B (reviews)     wait complaints, or wait blamed on online orders
- B (reviews)     inconsistent service from staff
- C (reviews)     order accuracy
- D (opening)     named in a franchise filing as signed but not yet open
- E (POS)         their POS is visible in their online-ordering link
- F (marketplace) they take orders through DoorDash, UberEats, Grubhub, Slice
- G (own ordering) they pay monthly for ChowNow, BentoBox or Popmenu

Olo is deliberately not a trigger. A genuine Olo customer is a national brand
at Shake Shack scale, outside the 3-15 band entirely, so an Olo row gets no
sequence rather than a wrong one.

Review scoring reads the REVIEW TEXT, not Google's topic chips. The chip
approach was dropped: chips cannot be tied to a quote, so nothing was checkable.
Score as a share of reviews read, never a raw count, and only count reviews at 3
stars or below -- "can't wait to come back" is praise, and an earlier version
scored it as a wait complaint.

E, F and G are all read off the restaurant's own site. E only fires on a vendor
that actually runs the POS; F and G fire on ordering layers, where we do NOT
know the POS underneath and must not claim we do. When a restaurant qualifies
for both F and G, G wins: naming ChowNow reads as having looked, naming DoorDash
reads as having guessed.

THE ONLY DATA I ACTUALLY HAVE  (updated 2026-09-12, this list has grown)

On the franchise rows (source: FDD filings):
first_name, last_name, company_name, brand, city, state, unit_count, num_llcs,
store_phone

On the independent rows (source: our own harvest of their website):
restaurant, city, address, website, pos_vendor, pos_evidence, pos_all,
units_seen, and on some rows review_category with a real quote in
review_evidence

On the Littrell rows: first_name, last_name, TITLE, restaurant, city, website

Personalize from those fields only. There is still no LinkedIn, no recent news
and no email history for anybody. Never write "I saw your post" or any line
implying research that did not happen.

But do not under-claim either. On an E, F or G row we really did read their site,
so "you take orders through DoorDash" is a fact we hold, with the matched string
saved in pos_evidence. Check the row before deciding a line is unsupported.

Two rules that come from actual bugs, not theory:
- `restaurant` arrives from licence registers as ALL CAPS with the legal suffix
  attached. Copy renders it through display_name(), so write {restaurant} and
  let it produce "5411 Empanadas", not "5411 EMPANADAS LLC".
- A first name only gets used when it plausibly belongs to the inbox. A filing
  listing Jennifer Deluca alongside chris@everydaycoffee.net gets the no-name
  variant, not "Hi Jennifer,".

PROOF POINTS
[TK] Pye has not supplied verified numbers yet.
Slots to fill: labor hours saved per week, average ticket lift on kiosk orders,
throughput at peak, payback period in months, one named comparable operator.
Never invent a figure. Write [TK] and keep going.

EMAIL STRUCTURE
Five parts, each with exactly one job.

1. SUBJECT. Lowercase. Two to four words, under 33 characters so it does not
   truncate on mobile. Name the specific thing: the trigger, the city, the brand,
   their POS. No punctuation tricks, no fake Re: or Fwd:, never "quick question".
2. OPENING LINE. This is also the preview text, so a generic first line kills the
   open even when the subject worked. Open on them and on one concrete observation.
   Never on me, never on Pye, never on a greeting that says nothing.
3. BODY. Name the problem, make the cost concrete, then give the mechanism in one
   sentence. Stop. One idea only.
4. ASK. One question, answerable in under five words. Never a calendar link and
   never fifteen minutes on a first touch.
5. SIGN-OFF. First name and Pye. Nothing else on email one. No links, no images,
   no banner, no phone number.

FRAMEWORK BY TOUCH
- Touch 1: PAS. Problem, agitate, solve. Opens on a pain they already have rather
  than on the product. Highest first-touch reply rate in B2B.
- Touch 2: a new insight, not a bump. Something true they did not already know.
- Touch 3: BAB. Before, after, bridge, using a matched comparable operator. Cannot
  be written until the proof points exist. Skip this touch while they are [TK].
- Touch 4: a different angle. A second trigger, or the objection nobody says aloud.
- Touch 5: graceful close. One line, and explicit permission to say no.
Never compress AIDA into a single cold email. The attention step is already spent
by the time they open it.

SEQUENCE
Four to six touches over two to three weeks. Days 0, 3, 7, 12 is the default.
Reply rate peaks at touch 2. Most positive replies land after touch 2 and nearly
all of them by touch 5. Never send a bare "just following up". Every touch carries
something new or it does not go out.

HARD RULES
- Email only. Never propose a phone call from me and never write as though I will
  be calling. I am not in the US.
- The ask books time with the Pye team, not with the sender.
- Under 100 words. Three to five sentences. Three short paragraphs maximum.
- Sixth grade reading level.
- One ask. No links in the first email.
- No attachments, no images, no signature block beyond a name.

VOICE
Plain and direct. Short sentences. An operator talking to an operator, not a
marketer selling. No hype, no exclamation marks, no dashes holding clauses
together. Vary sentence length. Open on a concrete noun, never on a wind-up.

NEVER USE
circle back, touch base, reach out, quick question, hope this finds you well, just
wanted to, synergy, game-changer, solution, seamless, leverage, revolutionize,
cutting-edge, unlock, streamline, in today's landscape, I wanted to reach out
because, is this a priority for you right now

CTA PATTERNS THAT WORK HERE
Ask something that costs under five words to answer. Do not ask for fifteen minutes
in a first email.
- Worth a look?
- Is counter labor the pinch right now, or is it something else?
- Want the two-minute version?
- Should I send the numbers for an operator your size?

</pye_outbound_brief>

<examples>

<example trigger="hiring counter staff">
Subject: counter staff in Doral

Saw you have counter roles open across the Doral stores.

Most twelve-unit operators I talk to are not trying to replace anyone. They want
the noon line to move when someone calls out. Kiosks take the order so the crew
can make the food.

Is staffing the pinch right now, or is it something else?
</example>

<example trigger="new location opening">
Subject: before the new store opens

Mitchell,

You are opening store 21. That is the cheapest moment to change hardware, because
nobody has built a habit around the old setup yet.

Pye runs kiosks, POS, and processing as one system instead of three vendors you
have to keep in sync.

Want the two-minute version?
</example>

<example trigger="wait-time complaints in reviews" note="no pitch at all, question only">
Subject: wait times

Sara,

Three of your recent reviews mention the wait, not the food. That is usually an
ordering problem rather than a kitchen problem.

How are you handling the noon rush without adding a head at the counter?
</example>

<example trigger="POS detected in ordering URL" note="shows the [TK] convention">
Subject: your Toast setup

You are running Toast in Round Rock.

Most operators bolt kiosks onto the POS they already have. It works until the
kiosk and the processing sit on different contracts and the rates drift apart.

Pye runs all three on one. Typical payback is [TK] months.

Worth a look?
</example>

<example trigger="follow-up, no reply" note="reply in the existing thread, no new subject">
Still looking at kiosks for the Jersey Mike's stores?
</example>

<counter_example note="never produce this">
Subject: Quick question about your operations

Hi Mitchell,

I hope this email finds you well! I wanted to reach out because I noticed your
impressive growth in the QSR space. At Pye, we are revolutionizing the restaurant
industry with our cutting-edge self-ordering kiosk solutions that seamlessly
integrate with your existing POS.

Would you be open to a quick 15-minute call this week to explore how we can help
you unlock operational efficiency?

Fails on: invented research that did not happen, six banned phrases, a pitch with
no observation in it, and a fifteen-minute ask in a first email.
</counter_example>

</examples>

---

## Why the rules are what they are

Measured cold-email data, not opinion.

**Subject line**
- Two to four words hits roughly 46% open rate. Performance falls off past seven.
- 33 characters or fewer is the only length that displays in full across every
  mobile client.
- All-lowercase beat Title Case by 21% across a 12 million email sample.
- ALL CAPS drops open rate 73% and trips spam filters.
- Personalised subject lines: 46% open versus 35%, and reply roughly doubles, 7%
  versus 3%. First name alone no longer counts as personalisation. Naming the
  company lifts opens 29%; naming a specific metric about them lifts it 42%.

**Length and shape**
- 50 to 125 words, with 75 to 100 the peak. Under 50 reads unfinished.
- 150+ words are 42% less likely to get a reply than emails under 50 words.
- Three to five sentences in three short paragraphs. Whitespace matters because
  almost all of these are opened on a phone.
- Sixth grade reading level, one clear ask.
- A cold email gets roughly nine seconds of attention.

**Frameworks, ranked for first-touch B2B**
- PAS beats BAB beats AIDA. PAS wins because it opens on a pain the reader already
  has instead of on your product.
- AIDA underperforms in a single cold email because the attention step is wasted.
  They already opened it. Spread AIDA across a sequence instead.
- BAB needs a matched case study. Sending an enterprise proof point to a small
  operator destroys credibility on the spot.
- QVC (question, value, close) is for reactivating people who went dark, and only
  when a genuine new trigger exists.

**Sequence**
- 68% of positive replies arrive after touch 2. 89% are in by touch 5.
- Reply rate peaks at follow-up 2 and drops about 17% at follow-up 3.
- Bare "just bumping this" emails now generate spam reports. Replace the bump with
  something new every time.

**Benchmarks to judge against**
- Industry average reply rate is 2 to 3%. Instantly's 2026 report puts it at 3.43%.
- A good 2026 reply rate is 10%.
- Signal-triggered campaigns hit 15 to 25%. This is the whole point of the four
  triggers above: timing beats copy. Signal-anchored plays report 5 to 20% reply
  against a ~3% baseline, which is a bigger lever than any framework choice.

Sources: Lavender cold email benchmark report, Instantly 2026 benchmark report,
Snov.io 10M+ email analysis, Unify GTM framework comparison.

The question-instead-of-a-meeting CTA is Josh Braun's poke-the-bear pattern: ask a
neutral question that makes the reader examine their current setup, rather than
asking for time before they have agreed there is a problem.

The one-line follow-up is Dean Jackson's nine-word email.

## Maintenance

- Fill the proof-point slots the moment Jègil supplies real numbers, and delete the
  [TK] rule line once they are in.
- If the list ever gains a website or LinkedIn field, update THE ONLY DATA I
  ACTUALLY HAVE. That section is the one that stops invented personalization.
- Keep the counter-example. It does more work than the rules above it.
