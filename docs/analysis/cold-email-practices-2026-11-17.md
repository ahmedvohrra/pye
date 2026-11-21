# Cold email practices vs our campaign, 2026-11-17

Desk research only. No Instantly, HubSpot, Apify or paid API calls; nothing sent. Our numbers come from the brief, `docs/analysis/2026-11-16.md`, `build/sequences-backup-2026-11-17.json` and `data/interested.csv`. Evidence grades: **strong** = primary source or large dataset with a stated method; **medium** = large vendor dataset, method thin; **weak** = vendor blog, opinion, or tiny test.

## Summary: top 5 changes, ranked by expected impact on meetings

1. **Fix the step from interested to meeting (1 of 9 today).** One price sheet, one processing sentence, pre-approved reply templates so a lead gets an answer within about an hour of US business time, two proposed times instead of a link, and Jègil calls the published business number the same day. Effort: low to medium, needs Jègil. Evidence: our 11% vs vendor ranges of 15 to 60% (weak); HBR 2011 and InsideSales/MIT on response speed (strong but old, inbound leads); Gong on specific-time asks once a deal is live (medium).
2. **Put the real monthly price in touch 1 or 2 and drop "You don't pay for the hardware. We do."** Effort: low, needs Jègil's number. Evidence: every interested lead asked price and both who got one went quiet (ours, n = 2); the FTC case against Toast's "$0 hardware" (strong, primary); price-early advice for small deals (weak).
3. **Move volume to SO, D/FDD and `pos_directory`; cut H multi-location and stop Littrell.** Effort: low. Evidence: Smartlead (850M emails) and Hunter (31M) both find targeting and list quality beat copy (medium); our H has 1 interested in 520 reached.
4. **Swap "Worth ten minutes?" for an interest or offer CTA and move the cash paragraph into touch 1.** Effort: low. Evidence: Gong's 304K-email study, interest CTA best in cold email (medium); the cash paragraph produced 3 of 9 interested replies (ours).
5. **Take the calendar link and second link out of touch 3; keep tracking off; watch per-campaign bounce.** Effort: low. Evidence: Hunter, 7.4% reply without tracking vs 4.4% with (medium); one A/B of a link in email 1 at 5.1% vs 9.4% (weak); Instantly auto-pauses at 5% bounce.

Personalized kiosk pages rank below these five: no rigorous evidence for cold use, but they are a good fit as a reply to an interested lead.

---

## 1. Benchmarks: are we good or bad?

**What the evidence says.**

| Source | Data | Number | Grade |
|---|---|---|---|
| Instantly 2026 report | "billions" of sends, all of 2025 | 3.43% replies per send, top quartile 5.5%, top 10% 10.7%; 58% of replies come from step 1 | medium |
| Smartlead State of Cold Email 2026 | 850M emails, Jan to Jun 2026 | Median 0.74% of contacts reply (135 contacts per reply); top 25% 1.43%; top 10% 2.63%; top 5% 3.85% | medium |
| Hunter State of Cold Email | 31M emails, 2025 | 4.5% sequence reply rate; sales use case only 3% | medium |
| Belkins follow-up study | 7.5M emails, 12 months | 0.59% per-send reply at step 1, about 0.2% appointments per send from step 3 on | medium |
| Vendor blogs on positive replies | none stated | 0.3 to 2% of leads, "elite" 3%+ | weak |
| Vendor blogs on positive reply to meeting | none stated | 15 to 60%; 30 to 50% for transactional deals | weak |

The reply benchmarks disagree by a factor of ten because they measure different things (per send vs per contact, auto-replies in or out). None is restaurant-specific. Nothing published covers restaurant owners.

**Where we stand.**

- Replies: 34 of 1,296 leads (2.6%) is near Smartlead's top 10% for contacts that reply. Per send it is 0.74%, far under Instantly's 3.43%. Human replies at about 1% of leads sit between Smartlead's median and top quartile. **Verdict: reply rate is average to decent for cold mail to small businesses.**
- Interested: 9 of about 1,909 reached, 0.47%. Bottom of the weak 0.5 to 1.5% "average" band. **Verdict: below average, not broken.**
- Meetings: 1 of 9 interested, 11%. Below every vendor range, including the most pessimistic (15%). Per reached it is about 0.05%, against Instantly's illustrative 0.5 meetings per 100 sends. **Verdict: this is the weakest link, and the cheapest to fix, because these leads already raised their hand.**

The arithmetic: at the 30 to 50% range vendors quote for transactional deals, our 9 interested would be 3 to 4 meetings. No other change on this list can triple meetings without sending more email.

## 2. Copy

**What the evidence says.**

- **Length.** Smartlead: first emails under 50 words got 1.47% reply vs 1.03% at 100 to 149 words (medium). Instantly: top performers under 80 words (medium). Hunter found 20 to 39 words best and warns that cutting length does not cause the lift (medium).
- **Subject lines.** Belkins, 5.5M emails: 2 to 4 words open best (46% vs 34% at ten words), personalized 46% vs 35% (medium; opens are inflated by Apple Mail, so treat as direction only). Hunter: "Quick question" style subjects did worse (2.5% vs 2.9% reply).
- **Personalization.** Hunter: body with two custom attributes 5.6% reply vs 3.6% with none (medium). The popular "signal-based lifts replies 56%" or "2 to 3x" figures could not be traced to a primary dataset (weak). Smartlead's view is that targeting beats wording.
- **CTA.** Gong, 304,174 emails, success = meeting within 10 days: the interest CTA ("is this worth exploring?") was the best performer in cold email; asking for time does better only once a deal is live (37% specific vs 25% interest). Vendor study, no per-group sample sizes (medium).
- **Price up front.** No controlled study found. One vendor framework says to state an exact price for deals under about $5,000 a year with one buyer, because the reader can qualify themselves (weak). Pye at $179 to $249 a month per kiosk is in that band.
- **Follow-ups.** Instantly: follow-ups written like a reply beat formal ones by about 30% (medium). Belkins: step 3 produced 35.6% of email-sourced meetings, more than steps 1 and 2 combined (medium).
- **Breakup emails.** One vendor claims a 9.8% reply rate for breakup emails (weak, method not shown). No good evidence either way.

**Where we differ.**

- Length and subjects already match the evidence: touch 1 is about 50 words, subjects are 4 to 5 words, lowercase, with the restaurant or POS name.
- Personalization is already signal-based where it matters (POS they run, new franchise signed, own online ordering). H multi-location has the weakest signal ("You run X in Y"), and it is the worst campaign.
- **Every touch 1 ends "Worth ten minutes?"**, which is a time ask. Gong's data says that is the weaker CTA for cold email.
- **The cash paragraph, our only copy that has worked three times, sits in touch 2**, so leads who ignore touch 1 never see our best argument in the email they are most likely to answer (58% of replies come from step 1 per Instantly).
- "You don't pay for the hardware. We do." reads as free, then the reply quotes $179 to $249 a month. That is the pattern the FTC is suing Toast over.

**Concrete change.**

1. Touch 1 for SO, E and D: open with the signal line, then the cash paragraph, then one price line Jègil confirms (for example "[$X a month per kiosk, nothing upfront, card rates unchanged]"), then an interest or offer CTA such as "Want photos and a reference site?" Draft B in `2026-11-16.md` is already this shape.
2. Run it as an A/B variant against the current touch 1 inside the same campaigns. Measure interested and meetings per 100 reached, not replies; a price can win replies and lose meetings, or the reverse.
3. Do not add a breakup email back. Touch 4 drew one "remove us" and one "Sure" that went nowhere.

## 3. Sequencing

**What the evidence says.**

- **Number of touches.** Hunter (31M emails): 3 messages is the best point, 6.8% total reply vs 3.3% for one message; 4 or more did worse this year (medium). Instantly says 4 to 7 (medium; Instantly earns more from longer sequences). Belkins sees a small uptick at step 4 (0.34% vs 0.30% at step 3).
- **Gaps.** Instantly advises 3 to 4 days, 7 for enterprise (advice, not data). Our day 0, +3, +7 fits.
- **Day and time.** Instantly: Wednesday best, Tuesday to Thursday strong. Smartlead: replies peak at about 7am recipient time, afternoon worst; day of week moves reply rate only 0.82% to 0.91%. Hunter: day of week had no meaningful effect. Valpak survey of small business owners: restaurant owners prefer Tuesday and Wednesday, 9 to 11am (47%) or 3 to 6pm (41%) (survey of preferences, weak).
- **Threading.** No head-to-head test found. Reply-style follow-ups do better (Instantly, medium).

**Where we differ.** We already run 3 touches, threaded with empty subjects, on a reasonable spacing. Sends go 10:00 to 11:30 `America/Detroit`, which lands at 07:00 for the Pacific third of the list. That is not bad per Smartlead's 7am peak, and the decision already logged in TODO (a Pacific campaign set for new batches) is right.

**Concrete change.** None needed to cadence. Low impact either way; do not spend effort here. If anything, move the US window to start Tuesday rather than Monday, since Friday and Monday carry more auto-replies (Instantly).

## 4. Turning interested replies into meetings

**What the evidence says.**

- **Speed.** HBR 2011 ("The Short Life of Online Sales Leads", audit of 2,241 US firms): firms that replied within an hour were about 7 times more likely to qualify the lead. InsideSales/MIT 2007 (15,000+ leads): 5 minutes vs 30 minutes, about 21 times more likely to qualify. Both are old and about inbound web leads, but a cold-email reply is the same moment: the buyer is at their inbox now (strong method, old, adjacent context).
- **What to send.** Once a lead is engaged, Gong finds specific-time asks win (37% vs 25% interest CTA). A Chili Piper test on 100 follow-ups found proposed times booked about 13 times more than a bare calendar link (weak, tiny sample, vendor).
- **Phone.** Belkins: calls reach 18.6% of prospects vs 0.45% for email, and calls produced 33.6% of their 2025 appointments (medium). For us, phone is allowed only for leads who replied with interest, using the business's published number found by hand.

**Where we differ.**

- Every reply needs Ahmed's approval of exact words in chat, and Ahmed is about 10 hours ahead of US Eastern. A lead who replies at 11am Eastern can wait into the next US day. That alone could explain part of the 1 in 9.
- The price answer changed between threads ($179 all in vs $199 to $249 or $3,800 plus $89), and the first answer on processing ("We make our money on the software and the card processing") invited the doubt.
- The calendar link is in touch 3, sent to people who have not said yes.

**Concrete change.**

1. Jègil fixes one price sheet and one sentence on card processing. Nothing else in this plan matters as much.
2. Ahmed pre-approves 4 to 5 reply templates in `send_followups.py` (price, which POS, approved vendor, what it looks like, not now), with only the name and POS filled in. That keeps the "approved exact words" rule and removes the wait. Target: answer inside one US business hour.
3. Every reply to an interested lead ends with two specific times in the lead's time zone, not a link; the calendar link goes in only if they ask.
4. Jègil calls the published business number the same day (already in TODO; `docs/drafts/interested-leads.xlsx`).
5. "Not now" leads (Malelani) go to a dated re-contact, not more email now.

Effort: low to medium. Metric: meetings per interested lead. With 9 to date this needs about 10 more pricing threads to read.

## 5. Deliverability in 2026

**What the evidence says.**

- **Google (primary).** All senders: SPF or DKIM, valid PTR, TLS, spam rate below 0.3%. Bulk senders (about 5,000 a day to personal Gmail): SPF, DKIM and DMARC, alignment, one-click unsubscribe; aim under 0.1% spam. Since November 2025 Gmail has been ramping up enforcement with temporary and permanent rejections. Postmaster Tools v2 dropped the domain and IP reputation dashboards; Compliance Status and spam rate remain.
- **Microsoft (primary).** Over 5,000 a day to Outlook.com: SPF, DKIM, DMARC at p=none or stricter, aligned. Non-compliant mail goes to Junk since 2025-05-05, rejection later.
- **Yahoo.** Spam rate under 0.3%, one-click unsubscribe for bulk mail, honour opt-outs within two days (secondary sources citing Yahoo).
- **Volume and bounce.** Instantly: no more than 30 sends per inbox a day, bounce under 2%, auto-pause at 5% after 200 sends. Smartlead: median sender 13.9 a day per mailbox, typical bounce 1.54%, worst quarter 3.21%+.
- **Tracking and links.** Hunter: sequences without tracking 7.4% reply vs 4.4% with (medium; correlation). One vendor A/B: link in email 1, 5.1% vs 9.4% without (weak).
- **Lookalike domains.** Standard practice to protect the main domain; specific "how many" numbers are vendor opinion (weak).
- **Inbox placement tests.** Seed tests (GlockApps, about 150 seed addresses) beat warmup-pool scores, which are measured against other pool members; one example showed pool 95% vs seed 71% inbox (weak, illustrative).

**Where we differ.** Mostly fine. 270 a day across 3 domains is far below every bulk threshold. 30 per inbox is at Instantly's ceiling, twice Smartlead's median. Overall bounce 0.65% of sends is good. The problems are local: Littrell 4.5% bounce, G named 4.5%, H named 3.0%, all above 2%. Open tracking is already off. Touch 3 carries two links (the landing page and `meetings.hubspot.com/jegil`).

**Concrete change.**

1. Stop new Littrell uploads (already recommended); watch named G and H bounce.
2. Remove the HubSpot meetings link from touch 3; keep at most the one landing-page link, on our own domain.
3. Once a month, run a free manual placement check: send touch 1 from each domain to a few personal Gmail, Outlook and Yahoo test inboxes we control and record inbox, promotions or spam. A paid seed test (GlockApps) costs money, so ask first.
4. Keep the plain-text "reply and I'll stop" opt-out and the postal address. One-click unsubscribe is not required at our volume.
5. Do not raise per-inbox volume. If more capacity is needed, add mailboxes (TODO already plans 9 more after the copy fix).

## 6. Personalized kiosk pages

**What the evidence says.** No controlled study isolates a per-lead landing page in cold email. Video vendors claim 200 to 300% reply lifts (Sendspark) or 216% in one case study (Vidyard): vendor marketing, weak. The best adjacent data is negative for links early: Hunter's tracking result and the one link-in-email-1 A/B above.

**Where we differ.** Pages already exist for five interested leads (`data/kiosk_pages/`: Arty's, Luxe Daqs, Malelani, Manny and Olga's, Mr Gyros). The TODO plan is a cold test on 20 multi-unit leads in touch 2, on a Pye subdomain.

**Concrete change.**

1. Use the page first where evidence is least needed: as the asset in the reply to an interested lead, next to the price and two meeting times. That supports change 1, the biggest lever.
2. For cold use, keep it out of touch 1. Test it in touch 2 on the 20-lead pilot only after the price fix ships, so the two changes are not confounded. 20 leads cannot read a rate; treat it as a qualitative check (did anyone open it, did anyone mention it).
3. Host on our own subdomain, not vercel.app, as already planned.

---

## Sources

- Instantly, Cold Email Benchmark Report 2026: https://instantly.ai/cold-email-benchmark-report-2026
- Instantly, AI sales agent benchmarks 2026 (repeats platform numbers): https://instantly.ai/blog/ai-sales-agent-benchmarks-2026-the-complete-performance-report/
- Instantly, reply rate benchmarks: https://instantly.ai/blog/cold-email-reply-rate-benchmarks
- Smartlead, State of Cold Email 2026: https://www.smartlead.ai/benchmarks
- Hunter, State of Cold Email: https://hunter.io/the-state-of-cold-email
- Hunter, cold email word count: https://hunter.io/blog/cold-email-word-count
- Belkins, sales follow-up statistics: https://belkins.io/blog/sales-follow-up-statistics
- Belkins, subject line statistics: https://belkins.io/blog/b2b-cold-email-subject-line-statistics
- Lemlist, cold email benchmarks roundup: https://lemlist.com/blog/cold-email-benchmarks/
- Gong Labs, cold email CTA study: https://www.gong.io/resources/labs/this-surprising-cold-email-cta-will-help-you-book-a-lot-more-meetings/
- Lavender, cold email benchmark report: https://lavender.ai/blog/the-cold-email-benchmark-report
- FirstSales, pricing in cold email: https://firstsales.io/raw/pricing-in-cold-email.md
- Overloop, link in first email test (via search result): https://overloop.com/blog/cold-emailing-link-building
- Google, email sender guidelines: https://support.google.com/a/answer/81126
- Google, sender guidelines FAQ (November 2025 enforcement): https://support.google.com/a/answer/14229414
- Spam Resource, Google enforcement ramp-up: https://www.spamresource.com/2025/11/google-warns-sender-requirements.html
- Microsoft, Outlook high-volume sender requirements: https://techcommunity.microsoft.com/blog/exchange/strengthening-email-ecosystem-outlooks-new-requirements-for-high-volume-senders/4399730
- Yahoo Sender Hub FAQ: https://senders.yahooinc.com/faqs
- Mailgun, Postmaster Tools reputation data removed: https://www.mailgun.com/blog/deliverability/gmail-reputation-data-is-dead-now-what/
- GlockApps, seed list testing: https://glockapps.com/blog/email-seed-list-testing-get-the-best-results-with-glockapps/
- HBR 2011, The Short Life of Online Sales Leads (record): https://scholarsarchive.byu.edu/facpub/9711
- Chili Piper, speed to lead statistics: https://chilipiper.com/blog/speed-to-lead-statistics
- Valpak, best times to reach small business owners: https://www.valpak.com/advertise/?p=17395
- Sendspark, video prospecting claims: https://www.sendspark.com/resources/video-prospecting
- Cleverly, cold email statistics (meeting ranges): https://www.cleverly.co/blog/cold-email-statistics
- FTC v. Toast, 2026-10-29 (from the 2026-11-16 analysis): https://ftc.gov/news-events/news/press-releases/2026/10/ftc-states-take-action-against-toast-inc-over-hidden-unauthorized-fees-deceptive-subscription
