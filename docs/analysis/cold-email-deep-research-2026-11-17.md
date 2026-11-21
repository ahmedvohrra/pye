# Why cold email works, and what that means for Pye (deep pass), 2026-11-17

Desk research only. No Instantly, HubSpot, Apify or paid API calls, nothing sent. This builds on `cold-email-practices-2026-11-17.md` (the "first pass") and does not repeat its benchmarks, copy-length, CTA, cadence or sender-rule findings. Our numbers come from the brief, `docs/analysis/2026-11-16.md`, `data/interested.csv`, `build/sequences-backup-2026-11-17.json` and a read-only count of the send-ready list (via `sendable()`).

Evidence grades: **strong** = peer-reviewed study or primary government or company data with a stated method; **medium** = large trade or vendor survey with some method; **weak** = vendor blog, case study without a control, or anecdote.

## Summary

**The mechanisms that matter most for us.** A cold email gets a reply when four things line up: it reaches the person who decides, it names a problem that person already feels, it asks for something small and easy to say yes to, and someone answers fast when they do say yes. Wording tricks (framing, curiosity, urgency) move results only a little in the research. Who you reach, and what happens after the reply, move them a lot. Email is also a weak medium for asking: a lab study found people asked face to face complied about 34 times more often, and phone or video beat email too. So email should open the door and a human voice should close it.

**The 7 highest-value changes, ranked by expected effect on meetings.**

| # | Change | Effort | Evidence | How to test |
|---|---|---|---|---|
| 1 | Treat every interested reply as a hand-off to a human voice within the US business day: price, their own kiosk page, two times, and Jègil calls the published number. Never let email carry the close. | Low to medium, needs Jègil | Strong (Bohns lab studies on email vs voice; speed-to-lead) | Before and after, on the next 10 interested leads; target 4 of 10 to a meeting |
| 2 | Aim at owner-read inboxes. 7 of 9 interested replies came from `@gmail.com` addresses, which are about 28% of the send-ready list. Rank personal and owner addresses first; stop spending first touches on `info@` and guest-service inboxes. | Low | Medium (ours, n = 9, p about 0.01 if gmail is 35% of reached) | Stratify every campaign by inbox type; read interested per 100 by type after 4 weeks |
| 3 | Lead touch 1 with the cash problem, made concrete and local: card-only kiosks push cash payers back to the counter, and some cities and states require you to take cash. | Low | Medium (our 3 of 9; Fed cash share; McDonald's retrofit) | A/B touch 1, cash-first vs current, sequential rule below |
| 4 | Make the mockup offer a real small first yes: deliver an image of their menu on the kiosk inside a few hours, as an attachment in the reply, then ask for the call. | Low to medium | Medium (commitment and reciprocity research, small but real effects) | Track "yes to mockup" per 100 reached and mockup to meeting rate |
| 5 | Add one peer-proof line from a similar operator on the same POS (for example a SkyTab site in a named city), with permission. | Low, needs a live reference site | Medium (social-norm field experiments; Toast gets 1 in 5 deals from referrals) | A/B proof line vs none, only after test 3 ends |
| 6 | Add a physical touch for the top tier only: a printed mockup with a handwritten note, posted from the US, for multi-unit FDD operators and interested leads who went quiet. | Medium, costs money, needs a yes | Medium to weak (Post-it note study is strong but on surveys; direct mail ROI is trade survey) | 40 leads, 20 mailed, 20 held out; count replies and meetings |
| 7 | Open a POS dealer channel: Shift4 Dine (SkyTab) and SpotOn resellers already own the trust and the territory. | High, slow | Medium (Toast's partner and referral model) | Not an A/B; one dealer pilot, count intros per month |

Not on the list on purpose: gain vs loss wording, curiosity subject lines, and send-day tweaks. The research says they move little. Do not spend our scarce test volume on them.

---

## 1. The psychology of why a stranger replies

**What the evidence says.**

| Mechanism | Best evidence | What it is worth | Grade |
|---|---|---|---|
| Attention (pattern interrupt) | Sahni, Wheeler and Chintagunta, *Marketing Science* 2018: three randomized field tests, about 1.2M email recipients. Adding the reader's name to the subject raised opens about 20% (9.05% to 10.80%), leads about 31%, and cut unsubscribes about 17%. The authors say the name works by pulling attention to the rest of the message, not by adding information. A discount raised leads only when the email was also personalized. | Real, moderate. Attention is a gate, not a reason. | Strong |
| Relevance, and which level of personalization | Same study: cheap personal tokens buy attention. Corporate Visions, about 7,000 prospects: person-plus-company detail won opens, but industry-level detail won clicks by about 24%. The first pass found Hunter's 2-attribute lift (5.6% vs 3.6%). | The detail that moves replies is the one tied to the problem (their POS, their cash customers, their new store), not trivia about them. | Strong (attention); weak (B2B levels) |
| Reciprocity (give first) | Church 1993 meta-analysis of 38 mail-survey studies: prepaid incentives lift response; promised-on-return rewards do nothing; gifts in the first mailing averaged about +7.9 points vs +19.1 for cash. Gouldner's reciprocity norm is one of several explanations. | The gift must arrive before the ask and be unconditional to work. A mockup "if you reply" is a promised reward, not a gift. | Strong (surveys, not sales) |
| Commitment and small asks | Foot-in-the-door meta-analyses: real but small, r about .09 to .17 (Burger 1999 review). "But you are free" (reminding people they can say no): pooled g = 0.44 across 52 studies, but only 0.11 and not significant in the 7 low-bias studies, and stronger face to face. | Small first yes helps a little. Our "Reply and I'll stop" line already gives the freedom cue. | Strong (small effect) |
| Asking at all | Flynn and Lake 2008: people underestimate how often strangers say yes to a direct ask, partly because saying no has a social cost. Roghanizad and Bohns 2017: requesters thought email asks would work as well as in-person ones; in person was about 34 times more effective. A 2022 follow-up: if you cannot be there, video or phone beats email and text. | Email lacks the trust and social cost that make people say yes. Move to voice as soon as someone engages. | Strong (lab and field, not sales) |
| Social proof from peers | Goldstein, Cialdini and Griskevicius 2008: "most guests reuse towels" lifted reuse from 35.1% to 44.1%; "most guests in this room" lifted it further, close to 50%. The more similar the group, the stronger. Toast's CRO: 1 in 5 Toast deals come from referrals, and win rates rise with local penetration. | Proof works best from someone like the reader: same POS, same kind of store, same city. | Strong (norms); medium (Toast) |
| Loss vs gain framing | O'Keefe and Jensen 2006: 165 effect sizes, N = 50,780: loss framing is not generally more persuasive. Later reviews: message-design choices like this make little difference. | Do not test "you are losing cash sales" vs "you could take more cash sales". The wording barely matters; the problem does. | Strong |
| Curiosity gap | Loewenstein's information-gap theory (1994, background, not re-read here). No sales field study found. The first pass found "quick question" subjects did worse in Hunter's data. | Teasers cost trust with busy owners. Skip. | Weak |
| Authority | No field study found for cold sales email. | A recognisable name in the proof line (a known brand that runs Pye) is the only form worth using. | Weak |
| Timing and triggers | No controlled study for restaurant email. Our own data: the FDD "signed, not open" source has the only meeting (1 of 258 contacted, 3 interested). The franchisee is choosing vendors right now. | Trigger beats timing. A store opening is the strongest trigger we have. | Medium (ours) |

**What it means for Pye.** Our copy already does the cheap things right: short, plain, specific POS name, freedom cue. The gap is in two places. First, the "gift" is promised, not given: "Want me to send a mockup?" is a fine low-friction ask, but it is not reciprocity until the mockup exists. Second, the close happens in email, the weakest medium for asks.

**Concrete change.**

1. Keep the mockup CTA (already decided). When someone says yes, send the mockup image itself within hours, with one line of price and two call times. That turns a promised gift into a given one at the moment the person is paying attention.
2. Do not build tests around framing, curiosity or urgency lines.
3. Once a live reference site exists on SkyTab or SpotOn, add one line of similar-peer proof (change 5).

## 2. How restaurant operators buy technology

**What the evidence says.**

- **Who decides.** In single sites and small groups, the owner. Toast's CRO says owners and managers work long hours on site and "often don't respond to email or LinkedIn", which is why 75 to 80% of Toast's reps are field reps (medium). Our data qualifies that: 7 of 9 interested replies came from `@gmail.com` addresses, the owner's own inbox. In franchises, the franchisor may gate vendors: our Baskin-Robbins reply said "sell that to BR first", and another lead asked if Pye is an approved vendor.
- **What they weigh.** NRN's 2023 Restaurant Technology Outlook, nearly 400 operators: 74% put cost in their top three when vetting tech; cost is the top obstacle; 20% feel overwhelmed by tech options (medium). A consultant quoted there says restaurants average 15 to 20 tech vendors, and one group's rule is that a new tool must replace one (weak). The 2006 operator survey on self-service named cost and POS integration as the top two barriers (medium, old). Mr Gyros said our price was "too much, our margins are already thin".
- **Kiosk demand.** NRA Technology Landscape Report 2024 (primary): 65% of limited-service customers say they like ordering at a kiosk, and 63% paying at one. By generation the table runs from 82% down to 40%, with Boomers lowest. 1 in 4 operators planned to put money into self-order or self-pay in 2024: 30% limited-service, 20% full-service. 69% of operators say tech will augment, not replace, staff (strong for what it measures).
- **"Kiosks feel impersonal."** Square's 2025 Future of Restaurants (2,000 operators, 4,000 consumers, US, UK, Canada, Australia): more than a quarter of consumers want no automation at all; 74% are open to it only where a restaurant is short on staff; only about a third of operators agree kiosks and KDS raise productivity; 59% of consumers say they may not return after complicated ordering or payment (medium).
- **Why kiosks can raise the check.** Goldfarb, McDevitt, Samila and Silverman (Management Science): in 160,000 pizza orders, online orders carried about 14% more complex items and a few percent more calories than phone orders. Removing the clerk removes the embarrassment of a fussy or big order (strong). Vendor claims of 10 to 30% higher tickets are weak.
- **Cash.** The Atlanta Fed's 2025 data via Pew: cash is 14% of US consumer payments, down from 33% a decade ago (strong). FDIC 2023: 4.2% of households (5.6M) are unbanked, and two thirds of those rely entirely on cash; the rate is 10.6% for Black and 9.5% for Hispanic households (strong). Bloomberg 2019: McDonald's kiosks took no cash, cash customers still queued at the register, and franchisees who had spent up to $750,000 a store on upgrades faced retrofits (medium, press). A number of states and cities require businesses to take cash; New Jersey and Philadelphia are clear, other lists disagree on the count (weak to medium, check statutes before using one).
- **Seasonality.** Toast says guests dine out about 11% less in January; NPD found January traffic 6% under an average month and 11% under June (medium). Slow months free up the owner's time but sharpen the cost lens.
- **Where they hear about vendors.** No survey with a clean percentage was found. What exists points to vendors they already use (Toast: 42% try AI through existing vendors), trade shows (an NRA case where an owner sourced POS and kiosks at the NRA Show), food distributors (Toast and US Foods swap new-opening data and referrals), and referrals. Facebook groups and dealers: no data found.

**What it means for Pye.**

- The owner reads a personal inbox. That is the one place where email beats Toast's "they don't read email" rule.
- Cost is the first filter, and our offer reads as "free" and then quotes a monthly fee (first pass covered this). The fix is not just a price line, it is a price that sounds small against a cost they already feel.
- "No upfront cost" fits the cost filter. "Works with the POS you have" fits the integration barrier. "Takes cash" fits a real gap that even McDonald's missed.
- Sell the kiosk as help where the counter is short-staffed, not as a staff replacement. That is the frame both operators (69%) and customers (74%) accept.
- Franchise leads can be blocked by a vendor list we are not on.

**Concrete change.**

1. Ask Jègil for one cost sentence that compares the monthly fee to a labor hour, for example "[$X a month], about the cost of [N] counter hours". Use it in the price reply, not in cold copy, until it is checked.
2. Write a one-line answer for "kiosks feel impersonal": the kiosk takes the line, the person at the counter gets to talk to guests. Use it in replies only.
3. For franchise brands with an approved-vendor list, Jègil should get on the list before we mail more of that brand. Note it per brand in the TODO.
4. Expect January to be slow for replies but good for owners with time. Do not pause; do not raise volume either.

## 3. Case studies: what worked selling into restaurants

**What the evidence says.**

| Company | Motion | What the message led with | Grade |
|---|---|---|---|
| Toast | Founders spent hours with Boston restaurateurs; first customers were local independents, won by demo. Today 75 to 80% field reps, territory by density (800+ restaurants in one Miami patch), 1 in 5 deals from referrals, US Foods partnership for new-opening leads, prospects scored on current POS and size. About $10k ACV pays for field sales. | All-in-one POS with payments built in; local proof | Medium (SaaStr interview; Bessemer memo; MIT News) |
| Owner.com | Estimated 60 to 70% inbound, 30 to 40% outbound, 5 to 10% partners. Focus on the top 30,000 restaurants that fit its profile out of about 500,000. $499 a month, no long-term contract, no cancellation fee. Demo is a "personalized walkthrough". | More direct orders, less paid to delivery apps; no contract | Medium (Sacra estimate); weak on outbound tactics |
| ChowNow | $89 a month early on; waived fees for the first few months to speed onboarding; heavy phone and demo work in 2020. | Your own ordering, no commission | Weak (press and profiles) |
| Slice | Started by getting independent pizzerias' menus online; pitch was the tools big chains have, for mom-and-pop shops. | Independent vs chain | Weak (press) |
| Square | Self-serve, little cold outbound. | Simple setup | Not a model for us |
| McDonald's kiosks | Not a seller, a cautionary tale: card-only kiosks left cash customers at the counter. | n/a | Medium |

BentoBox: nothing usable found on its sales motion.

**What it means for Pye.** Every winner here either had people in the room (Toast) or removed risk at signup (Owner.com with no contract, ChowNow with free months). Nobody won restaurants on clever cold email. The pieces we can copy without field reps: aim at a scored short list rather than everyone, use local proof, use partners who already visit the store, and remove the contract risk that our interested leads asked about (Falafel City: "cost per transaction and contract"; quoted terms ran 24 or 36 months).

**Concrete change.**

1. Ask Jègil whether Pye can offer a no-lock-in start, for example a 90-day out, or a short paid trial. That is the risk reversal Owner.com and ChowNow led with. Do not put it in copy until he agrees.
2. Score the list the way Toast does: current POS (SkyTab, SpotOn first), unit count, owner inbox, new opening. Most of this exists in the master already.
3. Use the "independent vs chain" angle with care: "the same self-order kiosks the big chains use, with cash" fits single sites.

## 4. Multi-channel without calls or LinkedIn from us

**What the evidence says.**

- **Voice after engagement.** Roghanizad and Bohns 2017 and the 2022 follow-up: in-person asks far beat email, and phone or video beat email and text (strong, not sales). Jègil's SDRs calling interested leads on the published business number is allowed under the 2026-11-12 rule.
- **Direct mail.** ANA Response Rate Report 2021 (581 marketers, survey): letter-size mail to prospect lists returned 112% ROI. Later summaries put prospect-list response at about 4 to 5% (medium, self-reported). USPS's own material says adding mail to digital campaigns more than doubled revenue in its campaigns and that 63% of marketers saw higher response from coordinating them (weak, seller of mail).
- **Handwritten touches.** Garner 2005, *Journal of Consumer Psychology*: a handwritten Post-it on a survey packet raised returns to about 76% from 36% with no note; a note personalized with name and initials helped most on the longer, harder task (strong, surveys of university staff). Handwritten envelope claims of 92 to 99% opens come from vendors (weak). Hand-addressed pieces cost about $3 to $8 each against $1 to $3 printed (weak).
- **Personalized URLs on mail.** One vendor test with a control: about 25% more completed transactions over six months with a PURL, but a visit rate of only 0.3% (weak).
- **Retargeting.** Needs a pixel and a visitor; at our volumes almost nobody visits, so the audience would be tiny. No evidence for this use.
- **Video thumbnails.** Vendor claims of 2x to 4x reply lifts; no independent controlled study found (weak). Video in the *reply* to an interested lead fits the Bohns finding better than video in cold email.
- **POS dealers.** Shift4 runs a referral track and an Authorized SkyTab Partner track; the 2022 partner terms say partners must treat SkyTab as their primary product and not promote competing products alongside it (primary, may be out of date). Pye sits on top of SkyTab rather than competing, which may be allowed, but that needs a read of current terms. Toast built partner referrals with US Foods (medium).

**What it means for Pye.** The cheapest high-value second channel is the voice call we are already allowed to make, aimed only at people who replied. Mail is the only cold channel left, and it costs money, so use it where one deal pays for many letters: multi-unit FDD operators and interested leads who went quiet. Dealers are the long game.

**Concrete change.**

1. Interested lead: Jègil or his SDR calls the published business number the same US day (already in TODO). Add a 60-second screen recording of their own kiosk page if they do not pick up.
2. Mail pilot, needs Ahmed's yes on spend: 40 leads (20 mailed, 20 held out), each mailed lead gets a printed card with their own menu on the kiosk and a handwritten sticky note signed by Jègil, posted from the US. Send it 2 to 3 days before touch 2 so the email arrives after the card. Ballpark under $10 a piece; get a real quote first.
3. Dealer pilot: Jègil approaches one SkyTab reseller in a dense metro with a referral fee. Check the partner terms first.

## 5. Personalised assets (custom pages, mockups, videos)

**What the evidence says.**

- No independent controlled study of per-lead pages or videos in cold B2B email was found. Vendor numbers (216% more replies for Vidyard in one ABM case, "4x" attributed to Loom, 15% reply anecdotes) have no holdout or method (weak).
- The mechanisms behind them are solid: attention from personal content (Sahni et al., strong), reciprocity when the gift is unconditional and arrives first (Church, strong), and concreteness, since seeing your own menu answers "what does it look like", which 1 of our 9 interested leads asked outright.
- The first pass covered the link risk: links and tracking in early touches correlate with lower replies (medium).
- The one PURL test with a control saw a lift but a 0.3% visit rate (weak). Most people never open the asset; its value is for the few who do.

**What it means for Pye.** The kiosk page is best as proof for someone already engaged, then as a second-touch link for a small cold test (already planned). Two risks matter. A wrong menu, wrong logo or stale price on a page with the owner's name on it is worse than no page. And a page that scrapes a restaurant's menu and brand could look like we are trading on their brand if it is public and indexed.

**Concrete change.**

1. Every page: `noindex`, a hard-to-guess URL on our own subdomain, the restaurant's own menu checked by a human before sending, and a short line "Mockup made by Pye for [Restaurant]".
2. Measure in three numbers per page: opened (server log hit, no email tracking pixel), replied within 7 days, meeting within 14 days. Compare to matched leads without a page.
3. For the revisit campaign: hold out a random 50% of the eligible non-responders who get the same second email with no link. Without that holdout we cannot tell the page from the extra touch.

## 6. Deliverability as a mechanism

**What the evidence says.**

- Google's sender rules (first pass) say the spam rate Gmail uses counts what users report, and to stay under 0.3%. Google does not publish its filter formula. It lists authentication, reported spam, reputation, sending behaviour and content among its signals (primary, via the first pass).
- Vendors agree that replies, "not spam" marks and reading are positive signals and that ignoring or deleting unread is weakly negative (weak; no Google page states weights).
- Consumer Gmail and Google Workspace or Microsoft 365 tenants filter differently; business tenants add their own admin rules (weak).
- A seed placement test tells you where a message lands for a fresh seed inbox with no history with us, on that day. It does not tell you what an engaged or a hostile recipient sees, and it is a snapshot (first pass).

**Our list.** Of 2,421 send-ready leads: 678 (28%) are `@gmail.com`, 177 (7%) are other consumer mailboxes (Yahoo, AOL, Outlook, ISP mail), and 487 (20%) are role addresses such as `info@`. So about a third of our mail is judged by consumer filters that weigh user reports heavily, and that third is also where most interested replies came from.

**The mechanism, in plain terms.** Each reply, even "no", tells the filter a real person wanted to talk to this sender. Each "report spam" tells it the opposite, and a few of those count far more than many silent deletes. Our "Not for you? Reply and I'll stop" line turns people who would click spam into people who reply. That protects the inbox placement of every other lead. The 20 flat "no" replies from the 2026-11-16 count are a sign the opt-out works, not a problem.

**Concrete change.**

1. Keep the reply-to-stop line in every touch, and honour it the same day.
2. Answer every human reply, including "no thanks" (one approved template: "Understood, I won't write again"). It keeps the thread human and costs nothing.
3. Watch reputation by mailbox type: if `@gmail.com` reply rates drop while business domains hold, suspect Gmail placement first, copy second.
4. Monthly free placement check (first pass), and add one consumer Gmail and one Workspace test inbox to it, since we mail both.

## 7. Experiment design for a small list

**The core problem.** With about 500 new leads a week, only large effects can be seen. Two-sided test, 5% significance, 80% power, leads needed **per arm**:

| Baseline | Variant | Per arm | Weeks at 500 a week (two arms) |
|---|---|---:|---:|
| Interested 0.5% | 1.0% | 4,673 | 19 |
| Interested 0.5% | 1.5% | 1,553 | 6 |
| Human reply 1.5% | 3.0% | 1,533 | 6 |
| Human reply 2.0% | 3.0% | 3,825 | 15 |
| Human reply 2.0% | 4.0% | 1,141 | 4.5 |
| Interested to meeting 11% | 33% | 54 | many months |

So: **interested and meetings cannot be A/B tested at our volume.** Human replies can, if the change is big (roughly a doubling). Small copy tweaks cannot be read at all.

**Our week-on-week change shows the trap.** 12 replies on 230 the week before vs 8 on 497 last week is a significant drop (Fisher p about 0.01), but the two weeks mailed different segments, so it says nothing about copy. Interested, 2 vs 1, is noise (p about 0.24). Only a randomized split inside the same week and segment can separate copy from list.

**Rules.**

1. One test at a time, randomized 50/50 inside each campaign (Instantly variants), never week vs week.
2. Primary metric: human replies per lead reached, hand-labelled, auto-replies out. Secondary: non-negative replies (interested, question, "not now", referral). Guardrails: bounce, "remove me" replies, unsubscribes.
3. Test only changes we believe could double replies: the offer, the problem (cash), the first line's trigger. Not wording.
4. Use Evan Miller's simple sequential rule so we can look every day without fooling ourselves: fix N = 60 total human replies across both arms. Stop and call the variant better if its replies minus the control's reach 18 (two-sided, 2.25 times the square root of 60). Stop and call it a tie at 60 replies. Our simulation of this rule at a 1.5% baseline: about 3% false wins when there is no difference, about 80% power to catch a doubling, typically about 1,900 leads reached when the doubling is real.
5. Keep a log: start date, campaigns, arm sizes, replies by arm, decision.

## Experiments to run next 4 weeks

Volume: about 2,000 new leads (500 a week). Only one copy test can run at full size.

| Week | Test | Size | Metric | Stop rule |
|---|---|---|---|---|
| 1 to 4 | **Test A: touch 1 cash-first vs current touch 1** (current = the decided mockup CTA and "No upfront cost"). Cash-first opens with the counter-cash problem in one line, then the same CTA. Same subject, same touches 2 and 3. All US campaigns, 50/50. | About 1,000 per arm | Human replies per reached | Miller rule above: lead of 18 replies wins; 60 total replies is a tie; hard stop at day 28 = tie, keep the shorter copy |
| 1 to 4 | **Process change B: interested hand-off** (change 1). Not randomized; all interested leads. | Next 10 interested | Meetings per interested | Review at 10 leads. Success: 4 or more meetings. Under 2 meetings: the problem is price or product, not speed; take it to Jègil |
| 1 to 4 | **Observation C: inbox type.** Tag every reached lead gmail / other consumer / own-domain person / role. No change to sending. | All | Interested per 100 by type | Read at day 28. If gmail stays above 2x the role rate, rank gmail and named owner addresses first in uploads |
| 2 to 4 | **Revisit holdout D:** non-responders eligible for the kiosk page; 50% get the page link in email 2, 50% the same email with no link. | All eligible, split | Replies and meetings within 14 days | No early stop; read at day 28 as a lean, not a verdict |
| 3 to 4 | **Mail pilot E** (only with Ahmed's yes on spend): 20 mailed, 20 held out, top-tier multi-unit leads. | 40 | Replies and meetings | Read at 30 days after posting; with n = 20 per arm, only "zero vs several meetings" is readable |

Do not start the peer-proof test (change 5) until Test A ends; two copy tests on one list split the arms too thin.

## What would make this fail

1. **The product price, not the email.** If owners with thin margins think the monthly fee is too high, no copy fixes it. Mr Gyros said exactly that. Test B will show this first: interested leads who get a fast, clear price and a call, and still decline.
2. **Jègil's side is the bottleneck.** Every lever above ends in a call, a price sheet or a reference site that only Jègil can provide. If calls do not happen the same day, change 1 is worth nothing.
3. **Small numbers.** 9 interested and 1 meeting is not enough to know which segment works. The gmail finding could be a fluke (p about 0.01 to 0.09 depending on the reached mix, which we have not measured). Treat it as a ranking hint, not a filter.
4. **We over-test.** Running three copy tests at once on 500 leads a week produces "winners" that are noise. One test, one rule.
5. **The list runs dry.** The 2026-11-16 report put the dry date at 2026-12-16. A four-week test needs four weeks of fresh leads; if supply stops, the test stops with it.
6. **Cash law claims go wrong.** Lists of cash-mandate cities disagree. A wrong legal claim in a cold email to an owner in that city is worse than no claim. Use the legal line only for places verified from the statute.
7. **Personal pages backfire.** A wrong menu, a stale price or a public, indexed page with a restaurant's brand on it can read as careless or as trading on their name.
8. **Gmail reputation.** A third of our mail goes to consumer mailboxes judged by user reports. A spike in "report spam" from one bad segment can hurt the whole account, including the best-converting gmail owners.
9. **Franchise vendor lists.** For brands with an approved-vendor list, operator interest cannot turn into a sale until Pye is on the list. Email effort there is wasted until Jègil fixes it.
10. **Kiosk reluctance is real for some concepts.** Full-service and older-skewing customer bases like kiosks less (NRA: 40% of Boomers vs 82% at the top). Pushing kiosks to the wrong concept wastes replies and draws "remove me".

---

## Sources

**Read in full (fetched).**

- Evan Miller, Simple Sequential A/B Testing: https://www.evanmiller.org/sequential-ab-testing.html
- National Restaurant Association, Restaurant Technology Landscape Report 2024 (PDF): https://go.restaurant.org/rs/078-ZLA-461/images/NatRestAssoc_TechLandscapeReport_2024.pdf
- Square, Top Restaurant Trends 2025 (Future of Restaurants survey): https://squareup.com/us/en/townsquare/restaurant-trends
- SaaStr, 10 things that are different in vertical SMB sales with Toast's CRO: https://www.saastr.com/10-things-that-are-different-in-vertical-smb-sales-with-toasts-cro
- Bessemer, From Memo to IPO, Toast: https://www.bvp.com/atlas/from-memo-to-ipo-toast-takes-on-the-us-restaurant-industry
- Sacra, Owner.com profile: https://sacra.com/c/owner
- NRN, why tech efficiency is the biggest challenge for emerging operators (2023 Restaurant Technology Outlook): https://www.nrn.com/restaurant-technology/why-tech-efficiency-is-the-biggest-challenge-for-emerging-restaurant-operators-today
- Fast Casual, operators ready for self-service technology (2006 survey): https://www.fastcasual.com/news/survey-operators-are-ready-for-self-service-technology/

**Read through search abstracts and summaries (primary record where available).**

- Sahni, Wheeler, Chintagunta, Personalization in Email Marketing, Marketing Science 2018: https://econpapers.repec.org/RePEc:inm:ormksc:v:37:y:2018:i:2:p:236-258 and https://www.chicagobooth.edu/review/open-name-why-personalized-email-subject-lines-work
- But-you-are-free re-examination, Metapsychology 2020: https://open.lnu.se/index.php/metapsychology/article/view/2640
- O'Keefe and Jensen framing meta-analyses: https://www.cbsm.com/articles/33455-the-relative-persuasiveness-of-gain-framed-and-loss-framed-messages-for-encouraging-disease-detectio
- Flynn and Lake 2008, If you need help, just ask: https://ecommons.cornell.edu/entities/publication/9c0adbfb-985c-4f7d-aae3-96959822bc4c
- Roghanizad and Bohns 2017, Ask in person: https://uwaterloo.ca/management-science-engineering/news/face-face-request-34-times-more-successful-email and 2022 follow-up https://journals.sagepub.com/doi/10.1177/19485506211063259
- Church 1993 and incentive meta-analyses (National Academies summary): https://nap.nationalacademies.org/read/10206/chapter/6 and BLS https://www.bls.gov/cex/workshop/2016/symposium/monetary-incentives-and-response-rates.pdf
- Burger 1999, foot-in-the-door review: https://cbsm.com/articles/32623-the-foot-in-the-door-compliance-procedure-a-multiple-process-analysis-and-review
- Goldstein, Cialdini, Griskevicius 2008, A Room with a Viewpoint: https://www.sciencedaily.com/releases/2008/08/080822160338.htm
- Garner 2005, Post-it note persuasion: https://thedecisionlab.com/intervention/how-a-personalized-post-it-note-increased-survey-responses-by-113
- Goldfarb, McDevitt, Samila, Silverman, social interaction and self-service: https://www.fuqua.duke.edu/duke-fuqua-insights/mcdevitt-self-service and https://www-2.rotman.utoronto.ca/~agoldfarb/socialtransactions.pdf
- Pew on Atlanta Fed 2025 payment data: https://www.pewresearch.org/short-reads/2026/09/30/from-cash-to-credit-how-americans-payment-methods-have-changed-in-the-past-decade/
- Federal Reserve, 2025 Diary of Consumer Payment Choice: https://frbservices.org/news/research/2025-findings-from-the-diary-of-consumer-payment-choice
- FDIC 2023 National Survey of Unbanked and Underbanked Households: https://fdic.gov/household-survey/2023-fdic-national-survey-unbanked-and-underbanked-households-executive-summary
- Bloomberg 2019, McDonald's kiosks and cash: https://www.bnnbloomberg.ca/mcdonald-s-finds-a-flaw-in-its-ordering-kiosks-no-cash-accepted-1.1347439
- American Banker, places that mandate cash: https://www.americanbanker.com/payments/list/the-10-places-where-the-us-wants-to-mandate-cash
- Toast, January dining data: https://pos.toasttab.com/blog/on-the-line/january-foods-data
- NRN, January sales slump (NPD seasonality): https://www.nrn.com/consumer-trends/4-ways-restaurants-can-fend-january-sales-slump
- Toast, restaurant AI statistics (Voice of the Restaurant): https://pos.toasttab.com/blog/data/restaurant-ai-statistics
- Corporate Visions, B2B personalization study: https://corporatevisions.com/blog/b2b-marketing-personalization-study/
- Shift4 reseller program and SkyTab partner terms: https://shift4.com/resellers/ and https://www.shift4.com/pdf/Authorized-SkyTab-Partner-Program-Terms-and-Conditions.pdf
- ANA Response Rate Report 2021: https://www.ana.net/miccontent/show/id/rr-2022-01-ana-response-rate-report-2021
- USPS, direct mail and digital: https://www.uspsdelivers.com/direct-mail-digital-marketing
- Summit Direct Mail PURL case study: https://www.summitdm.com/wp-content/uploads/2023/09/SDM_CaseStudyFlyer_052723.pdf
- Handwritten mail vendor claims (weak): https://simplynoted.com/blogs/news/direct-mail-response-rates-handwritten-address-vs-printed-label-data and https://syncgtm.com/blog/should-b2b-sales-letters-be-hand-addressed
- Video prospecting vendor claims (weak): https://www.syncgtm.com/blog/personalized-video-emails-for-sales
- ChowNow early pricing and onboarding: https://productmint.com/chownow-business-model-how-does-chownow-make-money/
- Slice background: https://builtin.com/articles/slice-pizza-delivery
- MIT News on Toast's founding: https://news.mit.edu/index%2ephp/2019/toast-restaurants-0310
- Gmail engagement signals (vendor, weak): https://www.braze.com/resources/articles/gmail-email-deliverability-guide

**Background, not re-read for this pass.** Loewenstein (1994), The Psychology of Curiosity, Psychological Bulletin. Everything in the first pass's source list.

**Our own data.** `data/interested.csv` (9 rows), `docs/analysis/2026-11-16.md`, `build/sequences-backup-2026-11-17.json`, and a read-only count of `master_with_copy.csv` through `pipeline/sendable.py` (2,421 send-ready). Statistics computed locally: sample sizes by the standard two-proportion formula; Fisher exact tests; a 1,500-run simulation of the sequential rule.
