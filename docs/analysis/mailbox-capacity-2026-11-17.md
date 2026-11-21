# Do we need more mailboxes? (2026-11-17)

## Short answer

No, not now. The 9 mailboxes we have are the minimum for the current pace, and
they are not the bottleneck. Within about 4 weeks the bottleneck will be leads,
not mailboxes. More mailboxes would only use up the list faster.

## What we have (live from Instantly, 2026-11-17)

| | |
|---|---|
| Sending mailboxes in campaigns | 9 (jegil, littrell, rodrigo on pyekiosks.com, trypye.com, getpye.com) |
| Daily limit each | 30 |
| Daily capacity | 270 sends, weekdays |
| Per domain | 90 a day (well under the ~500 a day per-domain ceiling vendors quote) |
| Warming, not sending | ahmed.vohra@mypyepos.com (created today, for the revisit campaign) |
| Mailbox age | about 8 weeks, created 2026-09-23 |

Last 30 days: 4,566 sent, 1,296 new leads reached, 34 unique replies (2.6% of
new leads), 0 recorded bounces. We hit exactly 270 on every full weekday from
11-09 to 11-13, so the cap is binding today.

## The formula

Each new lead now costs 3 sends (touch 4 removed). So:

    mailboxes needed = new leads per day x 3 / 30

| New leads a day | Leads a month (21.7 weekdays) | Mailboxes at 30/day |
|---|---|---|
| 50 | ~1,085 | 5 |
| **90 (today)** | **~1,950** | **9** |
| 120 | ~2,600 | 12 |
| 150 | ~3,250 | 15 |

## Lead supply

| Pool | Leads |
|---|---|
| In active campaigns, never mailed | 1,167 |
| SkyTab/SpotOn storefronts (38% email hit on a 40-site test of 1,291 sites, before checks) | ~490 found, maybe ~350 after verify, HubSpot and ICP |
| Second contacts not verified, catch-alls held | ~580, mostly not sendable as is |
| **Realistic total** | **~1,500 to 1,700** |

At 90 new leads a day that is 17 to 19 sending days, so the pool runs out in
about 4 weeks. Over the last month we found about 1,300 leads. To justify more
mailboxes we would have to find more than ~2,000 a month, steadily.

## When to add, and how

Add mailboxes only when either of these holds for two weeks running:
- the runway report shows more than 20 sending days of unmailed leads, or
- the leads found per month go above ~2,000.

Then add one new domain with 3 mailboxes:
- about $25 a month (Google Workspace Business Starter is ~$8.40 a user
  monthly, $7 on annual), plus ~$12 a year for the domain
- 2 to 3 weeks of warmup before it sends
- that adds 90 a day, about 30 more new leads a day

Do not raise the 30 a day limit instead. The vendors quote anything from 25 to
150 a mailbox and disagree by about 4x. 30 is the conservative end, and with 0
bounces and a 2.6% reply rate, deliverability is the one thing working. Risking
it for volume we cannot fill makes no sense.

## Separate senders still needed

These are not about volume. They keep different audiences off the restaurant
domains:
- **Dealer campaign:** about 20 a day. One mailbox is enough. It can be a 4th
  mailbox on an existing Pye domain, or a fresh domain if Jegil wants dealers
  kept completely apart.
- **Revisit campaign:** ahmed.vohra@mypyepos.com, already warming. It sits on
  the main company domain, so keep it at 20 a day or less.

## Sources (vendor blogs, treat as rough ranges)

- https://smartlead.ai/blog/how-many-cold-emails-per-day
- https://www.fullenrich.com/content/how-many-cold-emails-to-send-per-day
- https://leadhaste.com/blog/cold-email-sending-limits-2026
- https://leadhaste.com/blog/google-workspace-cold-email-limits-2026
- https://www.emailvendorselection.com/google-workspace-pricing/
