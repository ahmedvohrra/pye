# Pye send plan

Built 2026-09-13, counts refreshed 2026-09-16 from `build/instantly/`. Numbers come from the export, not estimates.

## Before anything is sent

1. **Mailboxes warmed.** 9 inboxes: littrell@, rodrigo@, jegil@ on getpye.com, trypye.com, pyekiosks.com. Check Instantly's warmup score before launch.
2. **Every lead verified.** Run MillionVerifier on the lead files. Import only "ok" results. Drop "catch-all" and "unknown" for the first week.
3. **Legal footer (CAN-SPAM).** US cold email needs a real postal address and a way to opt out. Add a signature to every step, for example:

   > Jègil Dugger, Pye
   > [Pye's postal address, from Jègil]
   > Not relevant? Reply "no" and I won't follow up.

   Plain wording, no link. A reply opt-out is valid, and it keeps links out of touch 1.

## The campaigns

| Campaign | Leads | Priority | Why |
|---|---:|---|---|
| D-opening_named | 101 | 1 | Franchise owners opening a store, named, direct email |
| D-opening_no-name | 15 | 1 | Same trigger, no name |
| E-pos_named | 148 | 2 | POS we can see, named |
| E-pos_no-name | 324 | 3 | POS we can see, mostly info@ inboxes |
| F-marketplace_no-name | 75 | 4 | |
| F-marketplace_named | 24 | 4 | |
| G-own-ordering_no-name | 50 | 4 | |
| G-own-ordering_named | 44 | 4 | Too small to be its own campaign: move this lead into the no-name one |
| H-multi-location_named | 209 | 2 | 3+ locations, POS not visible on their site, named |
| H-multi-location_no-name | 379 | 3 | Same, no name |

Total: **1369 leads, 5,476 emails** (4 steps each).

## Instantly settings (every campaign)

| Setting | Value | Why |
|---|---|---|
| Steps | 4. Delays: +3, +4, +7 days | Matches the copy |
| Steps 2 to 4 subject | empty | Sends as a reply in the same thread |
| Open tracking | **off** | The tracking pixel hurts inbox placement |
| Link tracking | **off** | Rewritten links look like spam; the only link is in step 3 |
| Stop on reply | on | |
| Stop for whole company on reply | on | |
| Text only / no images | on | |
| Schedule | Tue to Thu, 8 to 11am, **lead's time zone** | State is filled on 99% of rows |
| Daily limit per inbox | week 1: 15, week 2: 20, week 3+: 25 | Ramp, not jump |
| New leads per day | about 30 in week 1 | Leaves room for follow-ups |

## Capacity

| Per inbox per day | Total per day | New leads per day | All first emails out in |
|---:|---:|---:|---:|
| 15 | 135 | ~33 | 11 days |
| 20 | 180 | ~45 | 8 days |
| 25 | 225 | ~56 | 7 days |

At the week-1 limit the whole list is contacted in about 2 weeks and every sequence finishes in about 4.

## Watch in week 1

- **Bounce rate over 2%:** pause and re-verify. Over 5% burns a domain.
- **Spam complaints:** any at all, pause that campaign and re-read the copy.
- **Replies:** Jègil owns them. Decide today who answers and how fast.

## Order of launch

1. D campaigns on day 1 (116 leads, best timing)
2. E-pos_named on day 3
3. E-pos_no-name on day 5
4. F and G together on day 7
