# Draft for Jegil: lead sourcing update (WhatsApp)

Rewritten 2026-11-03 against the 12:08 rebuild. Ahmed sends this.

WhatsApp, so no subject, no headings, short lines.

Numbers measured off master_with_copy.csv, not off the earlier drafts:
  176 verified emails from the SERP method reached the master
  93 send-ready now, all sequence E   (SkyTab 28, SpotOn 65)
  37 catch-all, held by the reputation policy
  46 already in Jegil's HubSpot        (SkyTab 8, SpotOn 38)
  1,349 send-ready at 21:45 on 2026-11-03, up from 1,164 before
  this work. This number MOVES: another session is working through the
  replies and suppressing opt-outs as it goes, so quote it with a time or
  recount before sending.
  counted with pipeline/sendable.py, NOT a hand-rolled filter. The 1,194
  and 1,266 and 1,269 in the earlier drafts were counted with
  "has a sequence and no blocked_reason", which is not the same test and
  undercounts by about 85. Use sendable() or the number is wrong.
  961 operators located and waiting on lookups
  $10.60 is the sum of actual run costs across both Apify accounts
  both accounts now spent: $19.10 of $19, and $4.87 of $5

The earlier drafts said 74 and then 129. Those counted rows added to the
file, which is not the same as rows that can be mailed: a row can land and
still be held as a catch-all or suppressed as an existing HubSpot contact.
93 is the number he can actually send to, so 93 is the number he gets.

The 46 HubSpot collisions are worth telling him rather than hiding. They
cost money to find and produced nothing sendable, but they are the only
independent check we have that the method finds real Pye prospects: a
quarter of what it found, he had already picked out by hand.

The line about other POS vendors stays hedged. The same trick works on
Toast, Square and Clover ordering domains, but those only pass his ICP at
3 or more locations, so it is NOT the same free win as SkyTab and SpotOn.
Also worth knowing internally: Harbortouch, POSitouch, Restaurant Manager
and Future POS were tested and have no ordering domains at all, so there
is nothing to find there.

---

Found a better way to get leads.

SkyTab and SpotOn host their customers' ordering pages on their own
domains, and Google indexes them. So we search those pages directly and
see exactly who runs each POS. Every restaurant comes with a link as proof.

Found about 3,400 operators this way, and pulled 176 verified emails out
of them.

Of those 176:
93 ready to send now (SkyTab 28, SpotOn 65)
37 are catch-all addresses, they go out later in small batches so we don't
hurt your domain
46 were already in your HubSpot

That last number is actually a good sign. A quarter of what the scrape
found, you had already picked out yourself. We just found them
automatically instead of by hand.

All 93 are now loaded in the campaigns and will start going out.

List is now about 1,350 ready to send, up from 1,164.

Honest part: finding them is cheap, getting an email is not. Most
independents don't publish one anywhere. 3,400 operators gave us 176.

Cost of all this: about $10.60. The Google Maps method we tried first cost
$6.58 and gave 5 leads.

We already have 961 more operators found and waiting. Their emails cost
about $4.50 and should give another 80 to 100. Both Apify accounts are
spent now, so that needs a top up when you want it.

After that we can run the same scrape on Toast, Square and Clover ordering
pages. One thing to note there: those only fit your criteria at 3 or more
locations, so the hit rate will be lower than SkyTab and SpotOn where any
size counts.

One thing I need from you: what counts as a qualified meeting for
invoicing. Booked, or held? No-shows? That's the only open item left on
your side.

---

## Notes for Ahmed

- If he asks why the number dropped from the 129 I said earlier: 129 was
  rows added, 93 is rows mailable. Catch-alls and HubSpot collisions eat
  the difference. Both are correct, 93 is the one that matters.
- The 93 were uploaded on 2026-11-03: 38 were already in Instantly from the
  first wave, 55 went in today. Verified by reading the leads back out of
  Instantly, not by trusting the API's 200s.
- Before uploading, a hygiene pass on the 55 caught 7 names that would have
  rendered as broken sentences: "running SkyTab at The.", "at Fancy.",
  "at Lorenzo's of.", "at Mamma Mia Italian Bistro of.", "at Hi-Ho Burgers
  and Brews-.", plus "venezia pizza" lower case and "Rock' N Sushi". All
  seven are fixed and the real names were confirmed off each restaurant's
  own website.
- Two of those were a renderer bug, not bad data: tidy_name() stripped a
  trailing city even when the city was the object of a preposition. Fixed
  in render_copy.py, and it repaired 2 more rows elsewhere on the list.
- Reading Instantly back also found 3 leads uploaded weeks ago still
  holding a broken name, including "The Star Hotel 246 SILVER ST, ELKO, NV
  89801". upload_missing.py only inserts, so it would never have fixed
  them. Patched in place.
- The $4.50 ask is real: 961 operators sit located and ready, and both
  Apify accounts are spent. Yes means a top up.
- Apify breakdown if he asks: $3.95 first pass, $1.79 sweep and depth,
  $4.87 city sweep and lookups.
- The price ask is GONE from this draft, and that is deliberate. The copy
  no longer quotes a monthly figure at all: the other session rewrote it
  around "You don't pay for the hardware. We do." and "a limited number of
  free kiosks left". So the four previous drafts' closing line was stale.
  Nothing is waiting on his price any more.
- Replaced it with the qualified-meeting definition, which is the real open
  item: it is what gets invoiced, and it is still undefined.
- Not in the message, and not worth raising unless he asks: one scraped
  address was a city government recreation inbox attached to a pizzeria.
  It verified clean and no filter would have caught it. Caught on a read.
