# Pye Enterprise: big-chain campaign (draft, 2026-11-26)

For corporate people at chains with roughly 50 to 2,000 US units (CIO, VP IT,
VP Digital, VP Ops, VP Franchise Ops, COO). Not sent, not uploaded.

## Selling points, all taken from Pye's own site

| Point | Source |
|---|---|
| Works with the POS they already run | QSR page "Integrate with existing POS" |
| Takes **cash (bills only, no coins)**, gives change in bills | QSR page, product pages, blog "cashless" posts |
| **No upfront hardware cost**, monthly subscription ("installments") | Home and product pages; kept by Ahmed 2026-12-02 |
| Install, menu setup, software, upgrades, support included | Home page |
| Lifetime hardware warranty | Home page |
| Free trial | Ahmed, 2026-11-26 (terms to confirm with Jègil) |
| Order size up 20% or more, upsell built in | QSR page claim |
| Wall-mount model saves floor space | Beignet page |
| LED lights and screens in brand colors | Beignet page, Dunkin' case |
| Multi-language and allergen menus | Product pages |
| Dunkin' Meadowlands: designed, integrated and installed in 90 days | Dunkin' case study |

One angle per touch, so each email stays short.

## Touch 1: POS fit + free trial

Subject: kiosks at {{Brand}}

Hi {{Greet}},

Pye puts self-order kiosks on top of the POS {{Brand}} already runs. No new
system, no retraining.

We can start with a free trial in a few stores so you judge it on your own
numbers.

Worth a short call?

{{sendingAccountFirstName}}

## Touch 2: cash (day 3)

Subject: cash at the kiosk

Hi {{Greet}},

Most kiosks are card only, so cash guests still line up at the counter.

Ours take cash and give change in bills, so every guest can use them and
the counter staff can cook.

Is cash still a real share of orders at {{Brand}}?

## Touch 3: no upfront cost (day 7)

Subject: no hardware bill

Hi {{Greet}},

A rollout usually stalls on the hardware budget. With Pye there is no upfront
hardware cost. It is a monthly plan that covers install, menu setup,
upgrades, support and a lifetime warranty.

So a pilot does not need a big capex request.

Who at {{Brand}} owns in-store ordering?

## Touch 4: proof + close (day 12)

Subject: 90 days, Dunkin'

Hi {{Greet}},

When Dunkin' opened at the Meadowlands, we designed, integrated and installed
their kiosks in 90 days, lit in their own pink and orange.

Happy to send a one-page pilot plan for {{Brand}}. If kiosks are not on the
roadmap, just say so and I will stop.

## Where the leads come from

1. `data/technomic_top500_2026.csv`: free Technomic Top 500 (Restaurant
   Business site). Kept ranks 40 to 500, counter service only, minus chains
   that already run kiosks (Shake Shack, Cava, Sweetgreen, Panda, Jack in the
   Box, Checkers, Carl's Jr, White Castle, Smashburger, BurgerFi, MOD, Tim
   Hortons, Sbarro) and minus brands we already pulled. 200 chains.
2. Wikidata brands with 50 to 2,000 US units, counter service: 38 more.
3. `pipeline/apify_leads_finder.py --titles build/enterprise_titles.txt`, then
   `pipeline/enterprise_pick.py` keeps 3 per chain, own-domain email only,
   IT/digital first, then ops, then CEO.
4. Plus 98 franchisor execs at 50 brands, already verified, split out of the
   franchise file into `build/enterprise_execs_from_fdd_2026-11-26.csv`.

5-chain test (Church's, Bojangles, El Pollo Loco, Marco's, Portillo's):
$0.025, 52 raw, 13 kept. Church's gave its SVP and CIO, VP Digital & Loyalty.

## To confirm with Jègil before this goes out

1. Free trial: how many stores, how long, who pays shipping.
2. "No upfront cost" kept by Ahmed 2026-12-02. Never "$0 today" or "free shipping" (Jègil).
3. OK to use the 20% order size claim (not used above, kept in reserve).
4. Dunkin' case study page has leftover template text ("It is recommended to
   complete the Executive Summary last...") under "The Situation". Fix before
   big chains read it.
5. lp.mypyepos.com/learn-more/ (the Speak to Specialist form) has hidden
   casino spam links injected (casinohappyhugo.fr, legzocasino1.de and
   others). The site is hacked. Other lp pages checked clean on 2026-11-26.

## v2 copy (2026-11-27, adds installments, cash, free trial, more site points)

Variables: {{Greet}} (first name), {{Brand}} (short chain name). 5 touches.

**T1 (day 0). Subject: kiosks at {{Brand}}**
Hi {{Greet}},
Pye puts self-order kiosks on top of the POS {{Brand}} already runs. No new system, no retraining.
We can start with a free trial in a few stores, so you judge it on your own numbers.
Worth a short call?

**T2 (day 3). Subject: cash at the kiosk**
Hi {{Greet}},
Most kiosks are card only, so cash guests still wait at the counter.
Ours take cash and give change in bills. Every guest can use them, and your team can focus on food.
Is cash still a real share of orders at {{Brand}}?

**T3 (day 7). Subject: no hardware bill**
Hi {{Greet}},
Kiosk rollouts often stall on the hardware budget.
With Pye there is no upfront hardware cost. You pay in small monthly installments, and that covers install, menu setup, upgrades, support and a lifetime warranty.
So a pilot does not need a big capex request. Who at {{Brand}} owns in-store ordering?

**T4 (day 11). Subject: fits the store**
Hi {{Greet}},
A few things chains like about Pye:
- wall-mount models for tight lobbies
- screens and lights in your brand colors
- menus in more than one language, with allergen info
- menu changes from a desktop, pushed to every store
Happy to show it on a 15-minute call.

**T5 (day 16). Subject: 90 days, Dunkin'**
Hi {{Greet}},
When Dunkin' opened at the Meadowlands, we designed, integrated and installed their kiosks in 90 days.
Happy to send a one-page pilot plan for {{Brand}}. If kiosks are not on your roadmap, just say so and I will stop.
