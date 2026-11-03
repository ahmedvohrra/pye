# Pye Outbound: Email Copy v3

Generated from the code that sends it, not retyped. Regenerate with
`python pipeline/copy_doc.py` after any copy change.

This replaces everything under "Live copy, as built 26 September 2026".

**905 send-ready leads, 14 campaigns.** Every sequence is 4 touches.
Touches 2-4 send as replies in the same thread, empty subject.
Delays: +3, +4, +7 days. Sending Mon-Thu, 10:00-11:30 Detroit.

## Named and no-name

Each sequence runs as two campaigns. The no-name one has no greeting at
all and opens on the observation instead. **739 of the 905 rows take it.**

Three separate rules send a row to the no-name copy, and each was written
after finding a real email about to go to a real person with the wrong
name on it:

1. **It is not a usable name.** "Hi CA", "Hi RTF", "Hi Palak AZ": state
   codes and fragments pulled out of franchise filings.
2. **It is a shared inbox.** A person's name on `catering@` or `info@`
   reads as a mailmerge the moment it lands, because whoever opens that
   inbox probably is not them.
3. **The address does not corroborate the name.** `chris@everydaycoffee`
   was going to be greeted "Jennifer", `gillian.goodman@loves.com` as
   "Joe". The rule asks for four letters of the first or last name
   somewhere in the address.

## The sequences

| | Leads | Greeted by name | No greeting | Trigger |
|---|---:|---:|---:|---|
| H | 303 | 66 | 237 | Runs 3+ locations, POS not visible |
| E | 247 | 51 | 196 | POS detected on their own site |
| D | 155 | 27 | 128 | Signed in a filing, not yet open |
| G | 81 | 22 | 59 | Pays monthly for its own ordering |
| SO | 47 | 0 | 47 | Runs SpotOn or SkyTab, any size |
| CS | 72 | 0 | 72 | Cold Stone franchisee, signed not yet open |
| F | 0 | 0 | 0 | Uses a delivery marketplace |

---

## H - they run several locations (303 leads)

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

---

## E - we can see their POS (247 leads)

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

---

## D - opening a location (155 leads)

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

---

## G - they pay for their own ordering (81 leads)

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

---

## SO - found by their POS (47 leads)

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

---

## CS - Cold Stone (72 leads)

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

---

## F - they use a delivery marketplace (0 leads)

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

---

## Notes on what is deliberate

- **The signature is a variable, not a name.** The nine mailboxes belong
  to three people, so two thirds of every send leaves from Littrell's or
  Rodrigo's address. Instantly fills in whoever actually sent it.
- **No links in touch 1.** The landing page and the booking link both sit
  in touch 3. A link in a first cold email from a domain registered on
  11 September is the most expensive thing we could add.
- **The scarcity line appears once**, at the end of touch 1. Repeating it
  on all four touches is what makes a sequence read as a blast.
- **Touch 2 answers what the catch is** on free hardware, in every
  sequence. Touch 1 does not, because the reader has not asked yet.

## Still needed from Jegil

1. Sign-off on the four sequences he has not seen. He approved the POS
   email; H is the biggest at 303 leads and he has not read it.
2. Who answers replies, and how fast. They land in the US morning.
3. Is 30 Burgers on SkyTab? It changes nothing above, where the proof
   line names no POS, but it decides what we can say to the 11 SkyTab
   operators on the list.
4. Warranty, hardware upgrades, menu setup, ongoing support: are any
   included? Competitors charge $1,500-$5,000 upfront per kiosk and most
   require switching payment processor. If any of those are yes, they
   are the strongest thing we have after free hardware, and they belong
   in touch 2. None of it goes in until he confirms.
