# Reply templates (DRAFT v2, 2026-11-18, waiting for Ahmed's approval)

Built from the real replies we have had (data/replies.csv, data/interested.csv).
Until Ahmed approves these exact words in chat, every reply still needs his
yes one by one. After approval, only the {placeholders} may be filled. Sending
still goes only through pipeline/send_followups.py.

Rules (Ahmed, 2026-11-18):
- **Never quote a price.** Scope (number of kiosks, setup) must be set on a
  call first.
- First reply to an interested lead: the meeting link, plus the landing page
  link if we have not sent it to them before.
- The follow-up after that: a link to their own kiosk page (their menu on a
  Pye kiosk). Build it before sending (pipeline/kiosk_pages.py).
- Reply in their thread, from the mailbox that wrote to them.

Placeholders: {first} = their first name if they signed with one, else drop
the name ("Hi there,"). {sender} = Jegil, Littrell or Rodrigo. {business},
{pos} only when we have evidence. {page} = their kiosk page link.
Links: MEET = https://meetings.hubspot.com/jegil
LP = https://lp.mypyepos.com/quick-service-restaurant/

---

## R1. Interested or "send more info" / "what does it look like?"
Seen from: Manny & Olga's, Runizee, Mr. Gyro's.

> Hi {first},
>
> Thanks for getting back to me. Here's a quick look at how it works: LP
>
> The easiest next step is a 10-minute call. We'll show you the kiosk and work out what fits {business}: MEET
>
> Best,
> {sender}

(If LP was already sent to them, drop the second sentence.)

## R2. Price, fees, processing or contract question
Seen from: Mr. Gyro's, Falafel City, Manny & Olga's, Malelani.

> Hi {first},
>
> Good question. Pricing depends on how many kiosks you need and how your counter is set up, so I don't want to guess and give you the wrong number.
>
> There's no upfront cost. On a 10-minute call we can set the scope and give you an exact number: MEET
>
> Best,
> {sender}

## R3. "Does it work with my POS?" / "Only SkyTab?"
Seen from: Luxe Daqs.

> Hi {first},
>
> Pye works with most POS systems, not only {pos}. Orders go straight into your POS like any other ticket, so your menu and reports stay the same.
>
> Tell me which POS you use and I'll confirm, or we can check it together on a quick call: MEET
>
> Best,
> {sender}

(Before sending, Jegil confirms that POS is supported. If it is not, do not send.)

## R4. "Where can I see it working?" / "Who uses it?"
Seen from: Arty's / reBar.

> Hi {first},
>
> Fair question. 30 Burgers runs Pye in all seventeen of their restaurants, and our closest live sites to you are in {nearest}.
>
> On a 10-minute call we can show you a live kiosk on video and answer anything: MEET
>
> Best,
> {sender}

## R5. Franchise approval ("Are you an approved vendor?" / "Sell it to the brand first")
Seen from: Baskin-Robbins franchisees (Dana, Robb).

> Hi {first},
>
> Thanks, that helps. Do you know who handles vendor approval at {brand}? If you can point me to them, we'll take it up with the brand directly.
>
> Best,
> {sender}

(Needs Jegil's answer on vendor status before any claim is made.)

## R6. Not now / no immediate need / maybe later
Seen from: Malelani Cafe, JuiceLand, Deerfield.

> Thanks {first}, I appreciate you letting me know.
>
> One quick question so I check back at the right time: is it the timing or the budget?
>
> Best,
> {sender}

## R7. "We already have kiosks"
Seen from: Mama Margie's.

> Thanks {first}, good to know.
>
> One question: do your current kiosks take cash? Pye's takes cash and gives change, which is where most kiosks lose orders. If that's a gap, happy to show you: MEET
>
> Best,
> {sender}

(One try only. If no answer, close it.)

## R8. Wrong person / referral / new address
Seen from: Pizza Luce, catering inboxes, several auto replies with a new contact.

> Thanks {first}, that helps. I'll reach out to {referral} directly.
>
> Best,
> {sender}

(Add the new address to data/referrals.csv. The referral gets a normal touch 1, never a reply in this thread.)

## R9. No / stop / not interested
Seen from: 12 leads.

No reply. The daily digest suppresses them (suppress.csv and the Instantly
blocklist).

---

## F1. Follow-up 2 to 3 days after R1 or R2, with no answer
Their own kiosk page. Build it first.

> Hi {first},
>
> I put {business}'s menu on a Pye kiosk so you can see how it would look at your counter: {page}
>
> Tap through and place a test order. If you like it, grab 10 minutes here: MEET
>
> Best,
> {sender}

## F2. Last follow-up, 5 to 7 days after F1, with no answer

> Hi {first},
>
> Should I close your file, or is a kiosk still worth a look for {business} later on?
>
> Best,
> {sender}
