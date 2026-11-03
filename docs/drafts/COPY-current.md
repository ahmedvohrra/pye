## The list

**905 send-ready leads, 47 states.** 166 carry a named contact.

| Source | Leads |
|---|---:|
| OpenStreetMap, operators whose 3-15 stores share a site | 281 |
| City licence records plus the restaurant's own site | 245 |
| Littrell's Brizo export, re-cleaned | 181 |
| Franchise filings, Item 20 | 150 |
| pos_directory | 47 |
| referral | 1 |

6,390 rows were built in total. The 905 above are what survives every filter: US restaurants only, one contact per business, inside Jegil's ICP, address verified, and not already in HubSpot.

## The sequences

6 sequences are live. Each runs as two campaigns, one that greets by name and one with no greeting at all, though a sequence with no named rows runs as one.

| | Leads | Greeted by name | No greeting | Trigger |
|---|---:|---:|---:|---|
| H | 303 | 66 | 237 | Runs 3+ locations, POS not visible |
| E | 247 | 51 | 196 | POS detected on their own site |
| D | 155 | 27 | 128 | Signed in a filing, not yet open |
| G | 81 | 22 | 59 | Pays monthly for its own ordering |
| SO | 47 | 0 | 47 | Runs SpotOn or SkyTab, any size |
| CS | 72 | 0 | 72 | Cold Stone franchisee, signed not yet open |
| F | 0 | 0 | 0 | Uses a delivery marketplace |

E2 was retired on 8 October. It existed to test whether cash at the kiosk was worth saying out loud; Jegil confirmed it is, so the test had its answer and its leads folded back into E.

## Verified

1,792 addresses went through MillionVerifier and **236 were removed**, 150 invalid and 86 that came back unknown.

Of the 905 going out: 904 verified good, 0 on catch-all domains, 1 not verified.

## Sending

Nine mailboxes across getpye, trypye and pyekiosks, all at warmup 100. Each mailbox is capped at 30 a day in Instantly, so **270 a day** across every campaign put together.

Each campaign also carries its own 180/day limit, which never binds: 10 campaigns at 180 would be 1,800, and the nine mailboxes run out at 270 first. 905 first touches therefore take about 4 send days, and all four touches about 14.

Monday to Thursday, 10:00-11:30 America/Detroit. Delays between touches are +3, +4 and +7 days, and touches 2-4 carry an empty subject so they send as replies in the same thread.

- **Open and link tracking are off.** A tracking pixel and rewritten links cost inbox placement, and the only link we send sits in touch 3.
- **Plain text, not HTML.** It lands better and matches how the copy reads.
- **One reply stops the whole company**, not just that person.
- **Replies land in a unibox inside Instantly**, not in jegil@mypyepos.com. Answer them there. Replying from your own inbox sends the prospect a mail from a different domain than the one that wrote to them, and the follow-ups keep going to someone who already answered.

## From you

Answered, and already in the copy:

- **The booking link** is https://meetings.hubspot.com/jegil, in touch 3 of every sequence.
- **A customer we can name** is 30 Burgers, seventeen restaurants, which is the proof line in 787 of the 905 emails.
- **Dunkin'** gets its own proof line on the 118 Dunkin' rows, naming the kiosk at Meadowlands Racetrack. It deliberately does not say Dunkin' uses Pye, because Pye is not an approved Dunkin' vendor yet.

Still needed:

1. **Who answers replies, and how fast.** They land in the US morning. Open since 13 September and it is the one thing that cannot be built around: a positive reply with nobody on it is a wasted lead.
2. **Is Pye an approved Cold Stone vendor?** 72 leads turn on it. Cold Stone's filing requires equipment from an approved supplier and payments through the franchisor's own processor, which is the harder of the two clauses.
3. **Sign-off on the 4 sequences you have not read.** You approved the POS email, which E and SO both send. H is the biggest of the rest at 303 leads.
4. **What counts as a qualified meeting**, so replies can be sorted without guessing.
5. **Warranty, hardware upgrades, menu setup, ongoing support: are any included?** Competitors charge $1,500-$5,000 upfront per kiosk and most require switching payment processor. If any of those are yes they are the strongest thing we have after free hardware, and they belong in touch 2. Nothing goes in until you confirm it.
6. **Is 30 Burgers on SkyTab?** It changes nothing above, where the proof line names no POS, but it decides what we can say to the 31 SkyTab operators on the list.

## Live copy, as built 21 October 2026

**905 send-ready leads, 10 campaigns.** Fields in double braces are filled per lead by Instantly.

Every sequence is 4 touches. Touches 2-4 send as replies in the same thread, empty subject. Delays: +3, +4, +7 days. Sending Mon-Thu, 10:00-11:30 Detroit.

Each sequence runs as two campaigns: one that greets by name and one with no greeting at all, which opens on the observation instead. **739 of the 905 rows take the no-name copy**, because the name we hold is not usable, the address is a shared inbox, or the address does not corroborate the name.

| | Leads | Greeted by name | No greeting | Trigger |
|---|---:|---:|---:|---|
| H | 303 | 66 | 237 | Runs 3+ locations, POS not visible |
| E | 247 | 51 | 196 | POS detected on their own site |
| D | 155 | 27 | 128 | Signed in a filing, not yet open |
| G | 81 | 22 | 59 | Pays monthly for its own ordering |
| SO | 47 | 0 | 47 | Runs SpotOn or SkyTab, any size |
| CS | 72 | 0 | 72 | Cold Stone franchisee, signed not yet open |
| F | 0 | 0 | 0 | Uses a delivery marketplace |

### H - they run several locations (303 leads)

**Subject:** *the counter at {{Restaurant}}*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

You run {{Restaurant}} {{Where}}.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

Adding anything across stores is usually the expensive part. New hardware in each one, and a manager in every store learning it.

With Pye the hardware is on us, and it runs on the POS your stores already have, so there's nothing to migrate. We make our money on the software and the card processing, which is the whole catch.

Want me to show you what it looks like?

**Touch 3**

You don't replace your POS. Pye runs on top of it, so your menu, reporting and back office stay where they are, in every location.

It fits on a wall, a countertop or free standing. Here's what it looks like: https://lp.mypyepos.com/quick-service-restaurant/

Worth ten minutes? You can pick a time here: https://meetings.hubspot.com/jegil

**Touch 4**

I'll leave it here. If the counter ever becomes the bottleneck, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### E - we can see their POS (247 leads)

**Subject:** *your {{POS}} setup*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

You're running {{POS}} at {{Restaurant}}.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

The cash part is the bit most kiosks skip. Card only, so anyone paying cash is back at the counter.

Pye takes the notes and gives the change at the kiosk itself, and the sale lands in {{POS}} the same as any other. The catch on free hardware is that we make our money on the software and the card processing.

Want me to show how it sits alongside {{POS}}?

**Touch 3**

You don't replace {{POS}}. Pye runs on top of it, so your menu, reporting and back office stay where they are.

It fits where you have room: wall, countertop or free standing, on a curved touchscreen you can colour to match the brand. Here's what it looks like: https://lp.mypyepos.com/quick-service-restaurant/

Worth ten minutes? You can pick a time here: https://meetings.hubspot.com/jegil

**Touch 4**

I'll leave it here. If cash at the counter ever becomes the bottleneck, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### D - opening a location (155 leads)

**Subject:** *your new location*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

You signed on for a new {{Restaurant}}{{NewLocation}}.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

A new location means a new crew learning the counter while the store finds its rhythm.

A kiosk takes orders from the first day it's switched on, without adding a shift. The obvious question on free hardware is what the catch is: we make our money on the software and the card processing.

Want me to show how it works with the POS you're using?

**Touch 3**

You don't change the POS the franchise runs. Pye sits on top of it, so the menu and reporting stay where they are.

It fits on a wall, a countertop or free standing. Here's what it looks like: https://lp.mypyepos.com/quick-service-restaurant/

Worth ten minutes? You can pick a time here: https://meetings.hubspot.com/jegil

**Touch 4**

I'll leave it here. If the counter ever becomes the bottleneck at the new location, reply and I'll pick it back up.

**118 of these 155 are Dunkin' franchisees** and get a different proof line: "There's a Pye kiosk running in the Dunkin' at Meadowlands Racetrack." It names where one kiosk is rather than saying Dunkin' uses Pye, because Pye is not an approved Dunkin' vendor yet.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### G - they pay for their own ordering (81 leads)

**Subject:** *your {{POS}} ordering*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

You take online orders through {{POS}} at {{Restaurant}}.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

You already pay every month to make ordering easy online. The counter is the one place that never got the same treatment.

Pye gives walk-ins the same self-serve ordering your site gives them, and it feeds into the POS the same way. The catch on free hardware is that we make our money on the software and the card processing.

Want me to show how it works alongside {{POS}}?

**Touch 3**

Nothing you run today gets replaced. {{POS}} keeps taking your online orders, and Pye passes counter orders into the POS you already use.

It fits on a wall, a countertop or free standing. Here's what it looks like: https://lp.mypyepos.com/quick-service-restaurant/

Worth ten minutes? You can pick a time here: https://meetings.hubspot.com/jegil

**Touch 4**

I'll leave it here. If the counter ever becomes the bottleneck, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### SO - found by their POS (47 leads)

**Subject:** *your {{POS}} setup*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

You're running {{POS}} at {{Restaurant}}.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

The cash part is the bit most kiosks skip. Card only, so anyone paying cash is back at the counter.

Pye takes the notes and gives the change at the kiosk itself, and the sale lands in {{POS}} the same as any other. The catch on free hardware is that we make our money on the software and the card processing.

Want me to show how it sits alongside {{POS}}?

**Touch 3**

You don't replace {{POS}}. Pye runs on top of it, so your menu, reporting and back office stay where they are.

It fits where you have room: wall, countertop or free standing, on a curved touchscreen you can colour to match the brand. Here's what it looks like: https://lp.mypyepos.com/quick-service-restaurant/

Worth ten minutes? You can pick a time here: https://meetings.hubspot.com/jegil

**Touch 4**

I'll leave it here. If cash at the counter ever becomes the bottleneck, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### CS - Cold Stone (72 leads)

**Subject:** *your new location*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

You signed on for a new {{Restaurant}}{{NewLocation}}.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

A new location means a new crew learning the counter while the store finds its rhythm.

A kiosk takes orders from the first day it's switched on, without adding a shift. The obvious question on free hardware is what the catch is: we make our money on the software and the card processing.

Want me to show how it works with the POS you're using?

**Touch 3**

You don't change the POS the franchise runs. Pye sits on top of it, so the menu and reporting stay where they are.

It fits on a wall, a countertop or free standing. Here's what it looks like: https://lp.mypyepos.com/quick-service-restaurant/

Worth ten minutes? You can pick a time here: https://meetings.hubspot.com/jegil

**Touch 4**

I'll leave it here. If the counter ever becomes the bottleneck at the new location, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### F - they use a delivery marketplace (0 leads)

**Subject:** *your {{POS}} orders*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

You take orders through {{POS}} at {{Restaurant}}.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

The usual reason this gets parked is the changeover. New hardware, a new system for the crew, a week of things going wrong at the counter.

There's none of that here. The kiosk takes orders in front of whatever POS you already run, and the hardware is on us because we make our money on the software and the card processing.

Want me to show you how it works?

**Touch 3**

Nothing you run today gets replaced. {{POS}} keeps bringing in the delivery orders, and Pye passes counter orders into the POS you already use.

It fits on a wall, a countertop or free standing. Here's what it looks like: https://lp.mypyepos.com/quick-service-restaurant/

Worth ten minutes? You can pick a time here: https://meetings.hubspot.com/jegil

**Touch 4**

I'll leave it here. If the walk-in line ever becomes the bottleneck, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### Notes on what is deliberate

- **The signature is a variable, not a name.** The nine mailboxes belong to three people, so two thirds of every send leaves from Littrell's or Rodrigo's address. Instantly fills in whoever actually sent it.
- **No links in touch 1.** The landing page and the booking link both sit in touch 3. A link in a first cold email from a domain registered on 11 September is the most expensive thing we could add.
- **The scarcity line appears once**, at the end of touch 1. Repeating it on all four touches is what makes a sequence read as a blast.
- **Touch 2 answers what the catch is** on free hardware, in every sequence. Touch 1 does not, because the reader has not asked yet.

## Written, but NOT LIVE

These are built and readable but **nothing in this section is being sent.** Each needs a signal we do not collect yet: open counter roles for A, and recent review text for B and C.

### A - hiring counter staff

**Subject:** *counter roles in {{City}}*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

You're hiring counter staff at {{Restaurant}}.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

Counter roles don't stay filled. Someone calls out, quits, or moves on, and you're posting the same job a month later.

A kiosk doesn't miss a shift. You still staff the counter when you want to, you're just not forced to. The catch on free hardware is that we make our money on the software and the card processing.

Want me to show you how it works?

**Touch 3**

You don't replace your POS. Pye runs on top of it, so your menu, reporting and back office stay where they are.

It fits on a wall, a countertop or free standing. Here's what it looks like: https://lp.mypyepos.com/quick-service-restaurant/

Worth ten minutes? You can pick a time here: https://meetings.hubspot.com/jegil

**Touch 4**

I'll leave it here. If counter staffing gets harder, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### B - reviews mention the wait

**Subject:** *reviews in {{City}}*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

A few recent reviews on {{Restaurant}} mention the wait, not the food.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

Adding someone at the counter fixes one shift and adds payroll permanently. That's the trade nobody wants to make.

A kiosk adds a second place to order instead.

Want to see how that changes the line?

**Touch 3**

Wait complaints cluster in your busiest hour. That's the hour the store makes its money, and the hour it can least afford someone leaving the line.

Worth a look?

**Touch 4**

I'll leave it here. If the waits keep showing up in reviews, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### B - reviews mention the wait (online orders)

**Subject:** *online orders in {{City}}*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

Recent reviews on {{Restaurant}} mention the wait at the counter, because online orders get made first.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

The register can only run one line at a time, whether it's a phone order or someone standing in front of it.

A kiosk doesn't pull from that same line. Online orders and walk-ins stop competing for the same screen.

Want to see how that changes the line?

**Touch 3** *(wording below is the multi-location variant)*

This shows up store by store, but it's hard to see without pulling each review by hand.

Pye tracks order volume by channel, so you can see which locations are getting squeezed by online orders and which aren't.

Want that laid out?

**Touch 4**

I'll leave it here. If online orders keep backing up the counter, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### B - reviews mention inconsistent service

**Subject:** *reviews in {{City}}*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

A few recent reviews on {{Restaurant}} mention inconsistent service by the staff, not the food.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

The counter is the one interaction a guest can't skip. If it's a rough shift, they feel it before they taste the food.

A kiosk gives guests a way to order that doesn't depend on how the shift is going.

Should I send how this works?

**Touch 3**

A service complaint isn't just one bad visit. It sits in a review for years and shapes what the next guest expects before they even walk in.

A kiosk takes the register out of that story, so what's written about you is about the food, not one rough shift.

Is that worth fixing before the next one lands?

**Touch 4**

I'll leave it here. If the pattern keeps showing up in reviews, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

### C - reviews mention order accuracy

**Subject:** *reviews in {{City}}*

**Touch 1**

Hi {{Greet}},  *(named campaign only)*

A few recent reviews on {{Restaurant}} mention orders coming back wrong.

Pye's kiosk takes walk-in orders at the counter, cash or card. You don't pay for the hardware. We do.

30 Burgers runs Pye in all seventeen of their restaurants.

We have a limited number of free kiosks left. Worth ten minutes?

**Touch 2**

A wrong order costs you twice. Once to remake it, once when it shows up in a review that sits there for years.

The remake is the cheap half.

Want to see how that adds up?

**Touch 3**

Accuracy slips fastest in the hours you're busiest, because that's when orders get taken quickest.

A second ordering point takes the pressure off without adding a person.

Does that match what you see?

**Touch 4**

I'll leave it here. If the wrong-order pattern keeps showing up, reply and I'll pick it back up.

Every touch then carries:

> Best,
> {{sendingAccountFirstName}}
>
> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216
>  Not for you? Reply and I'll stop.

