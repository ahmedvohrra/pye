# Pye: SEO, AEO and GEO plan

Drafted 2026-12-05. Planning only. Nothing on the live site was changed, nothing
was bought, no paid API was used. It builds on `docs/drafts/INBOUND-PLAN.md`
(2026-11-04), which already covers dealers, paid search and lead routing.

## The verdict in five lines

1. Pye is close to invisible today. On 10 buyer searches it shows up only twice,
   both on Bing, both from old pages. No listicle, review site or AI answer names it.
2. The open gap is **cash**. Nobody small owns "self-order kiosk that takes cash".
   The results are McDonald's news, Glory and Toast telling owners to send cash
   guests to the cashier. Pye can own this.
3. AI answers mostly repeat what other sites say about you. The strongest
   measured link to being named in Google AI Overviews is brand mentions on other
   sites (Ahrefs, 75K brands), not your own pages or backlinks. So half the work
   is off-site: Shift4 marketplace, Capterra, trade press, the "best kiosk" lists.
4. The other half is plain SEO: one clear, factual page per question owners ask.
   Google says AI Overviews need nothing special beyond normal good SEO.
5. Fix the live site's coin claim first. Bing shows our own page saying the kiosk
   gives coins. AI tools will repeat it.

Honest caveat: kiosk searches are low volume, and most owners ask their POS rep
or peers, not ChatGPT. Expect a slow build (3 to 6 months) and a few good leads,
not a flood. It is still cheap, and every page also helps cold email and ads.

---

## 1. Skill used

**coreyhaines31/marketingskills** (MIT, 64k stars, pushed 2026-12-03), skills
`seo-audit`, `ai-seo` and `schema`.

- Why: markdown only, no scripts, no hooks, no installs, no paid APIs. Our
  `copywriting`, `offers` and `product-marketing` skills already come from it.
  Covers AI crawlers, extractable content, schema, and notes Google dropped FAQ
  rich results in May 2026.
- Not installed globally. Read from a scratch copy and its checklists applied here.
  To add it for good, copy the three folders into `~/.claude/skills/`.
- Rejected: AgriciDaniel/claude-seo (good, but ~80 Python scripts, Chromium, a
  hook on every file action); zubair-trabzada/geo-seo-claude (`curl | bash`
  installer, spoofs GPTBot/ClaudeBot user agents).

## 2. Audit of what exists today

### mypyepos.com (main site, not WordPress)

| Check | Finding | Fix |
|---|---|---|
| Crawl access | robots.txt allows all. Googlebot, Bingbot, OAI-SearchBot, PerplexityBot, Claude-SearchBot, GPTBot all get 200. Good. | none |
| Title | "Restaurant Kiosks\|pay at table\|POS System in America\|USA - PYE" on home **and** product pages (same title on every page) | Unique title per page |
| Meta description | Keyword-stuffed list ("tempo QSR, pay at table, Restaurant Manager...") reused across pages | One plain sentence per page |
| H1 | 7 H1s on home, 6 on Eclair page, 0 on About | One H1 per page |
| Canonical | None on home, products, About, /shift4-new/ | Add self-canonical |
| Schema | **None** on home, products, About, /shift4-new/ | Organization, Product per kiosk, BreadcrumbList |
| Content | Home 648 words. Zero mentions of Shift4, SkyTab or SpotOn. Cash mentioned 3 times | Say the POS names and the cash point in text |
| Sitemap | Has junk: a URL with a `_gl=` tracking string, 7 `/feed/` URLs, duplicate URLs with and without slash, PDFs | Clean list of real pages only |
| /shift4-new/ | In the sitemap but not linked from the site, no schema, no canonical | Finish it or noindex it |
| 404 handling | A bad URL returns 307 redirect, not 404. `/llms.txt` returns the home page with 200 | Return real 404s |
| Speed | TTFB about 1.2 s, page 70-87 KB HTML, 161 images on home | Fine for now; lazy-load images |

### lp.mypyepos.com / mypyepos.com/blog/ (WordPress, Yoast)

- `lp.mypyepos.com/` 301s to `mypyepos.com/blog/`. Blog page took 18 s on first
  fetch, 3 s on posts. Slow host or no cache.
- Good: Yoast gives BlogPosting, Organization, Breadcrumb schema and canonicals.
- Bad: title suffix is "The Standard in the Restaurant and Retail Industry" on
  every post. Shift4 post title has a typo: "Pye Is An Official **Skift4** Kiosk
  Integration". That is the page that should rank for Shift4 kiosk searches.
- **`lp.mypyepos.com/quick-service-restaurant/` says "accept and dispense cash as
  well as coins" and lists "Coin Dispenser".** Bing ranks this page #8 for
  "restaurant kiosk that accepts cash". Wrong since Jègil confirmed bills only.
  Top fix of the whole plan.
- Casino spam: none found on the pages checked today (cleaned 2-3 Dec).

### C8 draft (pye-site-drafts.vercel.app/c8/)

Best of the three by far. One H1, clear title ("Self-Order Kiosks That Take Cash,
60-Day Trial | Pye"), good description, Organization + 2 Product + FAQPage
JSON-LD, says "No coins" plainly, 774 words, 3 scripts only.

At launch: remove `noindex` (both the meta tag and the `X-Robots-Tag` header in
`vercel.json`), point canonical and the schema logo/image URLs at the real
domain, add `offers` or at least `category` to Product, keep the FAQ (no rich
result any more, but the text is what AI tools extract).

C8 is one landing page. It cannot rank for SkyTab, SpotOn, opening or hotel
searches by itself. Those need their own pages (section 6).

### What search and AI answers say today

Checked 2026-12-05 with web search and Bing. Perplexity and DuckDuckGo AI need
sign-in or accepting terms, so they were skipped.

| Query | Who shows | Pye? |
|---|---|---|
| self-ordering kiosk that takes cash | Glory/Acrelec, McDonald's news, Toast support, FitSmallBusiness, GRUBBRR | No |
| restaurant kiosk that accepts cash | McDonald's, Glory, Toast, XPR, Quantic | Bing #8, the coin page |
| kiosk for SkyTab | skytab.com, dine.shift4.com, Shift4 help, maple.inc (Nov 2026 post), dealers | No |
| SkyTab kiosk integration | Shift4 help, Shift4 marketplace, G2, maple.inc | Bing ~#8 press release, ~#10 Pye YouTube |
| kiosk for SpotOn / SpotOn third party kiosk | spoton.com, Reddie Group, Capterra, listicles | No. Bing AI answer cites only SpotOn |
| restaurant kiosk that works with my POS | Toast, Oracle, SpotOn, Otter, Owner.com | No |
| best self-ordering kiosk for small restaurants | FitSmallBusiness, Toast, Clover, Otter, Chowbus, MerchantMaverick | No |
| hotel pantry grab and go kiosk | Impulsify, 365 Retail Markets, Stayntouch, Cantaloupe | No |
| POS and kiosk package for new restaurant | Toast, SpotOn, Square, Otter bundles | No |

Third-party pages that name Pye: Shift4 help article (install guide), Kiosk
Marketplace (4 articles, 2020-2022, one says coin dispenser), Vending Market
Watch (Shift4 deal 2021), Deliverect integration page, Krowdbase and other thin
directories, YouTube @mypyepos (3 videos). **No G2, no US Capterra, no Reddit, no
reviews anywhere.** Everything third-party is 2020-2022 material.

## 3. What drives AI citations (with evidence strength)

| Claim | Source | Strength |
|---|---|---|
| AI Overviews / AI Mode need no special markup or llms.txt. Indexed + snippet-eligible + normal SEO | developers.google.com/search/docs/appearance/ai-features | Strong (primary) |
| ChatGPT search only shows sites that allow OAI-SearchBot. GPTBot is training only | developers.openai.com/api/docs/bots | Strong |
| Perplexity: PerplexityBot indexes, obeys robots.txt | docs.perplexity.ai/guides/bots | Strong |
| Claude: Claude-SearchBot is the search index | support.claude.com/en/articles/8896518 | Strong |
| Brand mentions on other sites correlate 0.664 with AI Overview mentions; backlinks 0.218 | ahrefs.com/blog/ai-overview-brand-correlation (May 2025, 75K brands) | Strong data, correlation only |
| ~38% of AI Overview citations also rank top 10 | Ahrefs, 863K keywords | Medium |
| "Best X" listicles were ~44% of ChatGPT citations for software prompts | ahrefs.com/blog/best-lists-research (Dec 2025) | Medium |
| ...but listicle citations in ChatGPT fell 30% month on month in Jan 2026; G2, Capterra, Reddit, Wikipedia gained | seerinteractive.com (Feb 2026, 2M citations) | Medium-strong |
| Adding stats, quotes and sources lifted visibility up to 40% | GEO paper, Aggarwal et al., KDD 2024 | Strong method, lab benchmark, old engines |
| llms.txt: 97% of files got zero requests | ahrefs.com/blog/llmstxt-study (2026) | Strong |
| FAQ rich results fully deprecated 2026-05-07 | searchengineland.com | Medium |
| Bing index feeds ChatGPT | widely reported, not confirmed by OpenAI | Weak |

### Arguing against this plan

- **Correlation, not cause.** Big brands get mentioned and cited. Being cited
  may follow size, not the other way. We cannot buy size.
- **GEO is mostly SEO plus PR with a new name.** Google says so. The 40% figure
  is from a synthetic test. So do not pay anyone for "GEO".
- **The studies disagree** (listicle share from 17% to 71% depending on method)
  and most come from vendors selling AI-visibility tools. Citations churn monthly.
- **Owners may not search this way at all.** A franchisee asks the POS rep or
  other franchisees. The search channel may stay small whatever we do. That is
  why the Shift4 marketplace and dealer route (in INBOUND-PLAN) still rank above
  content.
- **Things we cannot move:** model training data, Wikipedia (Pye is not
  notable), Reddit (seeding gets banned and backfires), and Toast/Otter's own
  "best kiosk" lists.
- **Self-written "best kiosks" list:** still cited today, but Google's scaled
  content rules and Seer's falling numbers say it may stop working. Write one
  honest comparison, not a farm of them.

What survives the argument: allow the bots (done), fix wrong facts, publish one
factual page per real question, and get named on a few trusted third-party
sites. All four are cheap and help even if AI search never sends a lead.

## 4. Ranked plan

### This week (quick wins, free)

1. **Fix the coin claim** on `lp.mypyepos.com/quick-service-restaurant/` (remove
   "as well as coins" and "Coin Dispenser"). Ask Jègil's web person; we do not
   edit the live site. Also ask Kiosk Marketplace to add an update note to the
   2022 cash kiosk article.
2. **Fix the "Skift4" typo** in the Shift4 post title and give the post a real
   title: "Self-Order Kiosk for Shift4 Dine (SkyTab): Pye Integration".
3. **Set up Google Search Console and Bing Webmaster Tools** for mypyepos.com
   (free). Submit a clean sitemap. Bing also has an AI Performance report.
   Needs whoever owns the domain DNS.
4. **Unique titles and descriptions** on home and the 6 product pages. Draft
   text below in section 7. One H1 each.
5. **Confirm the Shift4 marketplace listing** is live under Shift4 Dine and that
   the help article stays up (it was 404 on 4 Nov, reachable again today).
6. **Start a monthly AI check**: same 10 queries in ChatGPT, Perplexity, Gemini,
   Google AI Mode, logged in a sheet. 20 minutes, Ahmed, by hand.

### 30 days

7. **Launch C8 on the real domain** with indexing on, as `/cash-kiosk/` or the
   home page (Jègil's call).
8. **Publish 3 core pages** on the new site, each with schema and a short FAQ:
   - Self-order kiosk that takes cash (bills only, change in bills, how the NV22
     recycler works, what it holds, why card-only kiosks lose cash guests)
   - Kiosk for Shift4 Dine (SkyTab), Restaurant Manager, Harbortouch, POSitouch,
     Future POS, Focus POS (one page, each brand named; confirm Focus first)
   - New restaurant opening package (Shift4 Dine $29/mo, free online ordering,
     kiosk, delivery setup). No "$0 today", no "free shipping"
9. **Claim Capterra and G2 listings**, then ask the 6 named customers in
   `docs/TESTIMONIALS.md` (Boys Burgers on SkyTab first) to post their quote as
   a review there and on Google. Also put the quotes on the site as text. Category review counts are tiny (0 to 43), so 10
   real reviews stand out.
10. **Google Business Profile** for Pye (Hoover, AL address), if it does not exist.
11. **Organization schema everywhere** with `sameAs` links: LinkedIn, YouTube,
    Instagram, Facebook, Capterra, G2, Deliverect page, Shift4 marketplace.

### 90 days

12. **Pitch the lists AI reads.** Send facts, photos and a demo offer to
    FitSmallBusiness, Merchant Maverick, maple.inc (owns "SkyTab kiosk" now),
    selforderkiosks.com, thegeeksclub ("SpotOn kiosk alternatives"), Chowbus.
    Ahmed drafts, Jègil sends. Angle: the only small-restaurant kiosk that takes
    cash and runs on Shift4 Dine.
13. **Trade press**: Kiosk Marketplace, QSR Magazine, FastCasual, Modern
    Restaurant Management, Restaurant Technology News. One story: cash kiosks
    for small operators, with the Meadowlands Dunkin' and Boys Burgers facts.
14. **One case study page per real install** with numbers Jègil stands behind.
15. **YouTube**: a 60 s video per page ("How the cash works", "Pye on Shift4
    Dine"). YouTube is one of the most cited domains in AI answers, and Pye
    already has a channel.
16. **Hotel pantry page** once the Holiday Inn install is live, with photos.
17. **SpotOn page only if real.** Pye has no SpotOn integration listed and SpotOn
    sells its own kiosk via Reddie. Do not publish "kiosk for SpotOn" until
    Jègil confirms a working integration. If confirmed, it is a near-empty query.
18. **Review in 90 days**: Search Console impressions, the AI check sheet, and
    form fills by source. Cut what shows nothing.

Skip: llms.txt (no engine reads it), paid AI-visibility tools, Reddit seeding,
a farm of AI-written blog posts, anyone selling "GEO".

## 5. Keywords and questions owners ask

No paid keyword tool was used, so volumes are unknown. These come from what
ranks today and the questions in our replies. Ranked by fit, not volume.

### Keyword test (Google Keyword Planner, US, Nov 2025 to Oct 2026, run 2026-12-05)

Ranges only (no ad spend on the account). "under 10" means Google showed no data.

| Keyword | US searches / month | Competition |
|---|---|---|
| self ordering kiosk | 1K to 10K | High |
| self checkout kiosk | 1K to 10K | High |
| restaurant pos system | 1K to 10K | High |
| skytab pos | 1K to 10K | Medium |
| square kiosk | 1K to 10K | High |
| self ordering kiosk for restaurants | 100 to 1K | High |
| restaurant kiosk | 100 to 1K | Medium |
| shift4 dine | 100 to 1K | Medium (rising) |
| toast kiosk / clover kiosk | 100 to 1K | Medium / High |
| micro market kiosk | 100 to 1K | High |
| best pos for small restaurant | 100 to 1K | High |
| skytab kiosk | 10 to 100 | Medium |
| shift4 kiosk | 10 to 100 | Low |
| spoton kiosk | 10 to 100 | Medium |
| does kiosk accept cash | 10 to 100 | Low |
| how much does a kiosk cost / restaurant kiosk cost | 10 to 100 | Low |
| self ordering kiosk price | 10 to 100 | High |
| restaurant kiosk software / system | 10 to 100 | Low / High |
| self ordering kiosk for food truck | 10 to 100 | High |
| new pos systems for restaurants | 10 to 100 | Medium |
| free online ordering for restaurants | 10 to 100 | Medium |
| best kiosk for restaurants | 10 to 100 | High |
| hotel grab and go market | 10 to 100 | Low |
| kiosk that takes cash, self ordering kiosk with cash, cash kiosk for restaurant, shift4 dine kiosk, skytab self order kiosk, hotel pantry self checkout, pos system for new restaurant | under 10 | none |

More ideas from Keyword Planner "Discover" (US, same dates):

| Keyword | US / month | Competition |
|---|---|---|
| self order kiosk / kiosk self ordering | 1K to 10K | High |
| kiosk self service | 1K to 10K | Low |
| kiosk cost | 100 to 1K | Low |
| self payment kiosk / kiosk payment | 100 to 1K | Low |
| fast food kiosk / kiosk for food | 100 to 1K | Low |
| restaurants with kiosks | 100 to 1K | Medium |
| self service kiosk for restaurants / self service ordering kiosk | 100 to 1K | Medium |
| restaurant self ordering kiosk / restaurant ordering kiosk | 100 to 1K | High |
| toast self ordering kiosk / square self order kiosk | 100 to 1K | High |
| point of sale kiosk | 100 to 1K | High |
| self ordering system for restaurants | 10 to 100 | Low |
| self service kiosk pos system | 10 to 100 | Low |
| cash kiosk | 10 to 100 | Low |
| best self ordering kiosk system | 10 to 100 | Medium |

Noise to ignore: coin counting / Coinstar, check-in, ATM, McDonald's and Taco
Bell kiosk searches (diners, not owners).

What it means:
- **Low-competition wins:** "kiosk cost", "kiosk self service", "self payment kiosk", "fast food kiosk".
- **Comparison pages:** "toast self ordering kiosk" and "square self order kiosk" show owners compare brands. A "Pye vs Toast / Square kiosk" page can catch them.
- **Volumes are small.** The whole niche is a few thousand searches a month in the US. SEO here is for quality, not volume.
- **Cash has almost no search demand by name.** People do not search for it, they need it. So cash is the hook on every page and in ads copy, not a page built to rank by itself. "does kiosk accept cash" (10 to 100, low competition) is the one cash question worth an FAQ answer.
- **SkyTab / Shift4 is the best SEO target.** "skytab pos" is 1K to 10K and "shift4 dine" is rising. "skytab kiosk" and "shift4 kiosk" are 10 to 100 with low/medium competition. A Pye page for Shift4 Dine / SkyTab kiosk can realistically rank.
- **Generic terms** ("self ordering kiosk", "restaurant kiosk") have the volume but high competition. Long-term only.
- **Cost questions** ("how much does a kiosk cost", low competition) are easy wins for a pricing page.
- **Hotel:** "micro market kiosk" (100 to 1K) is the real hotel term, not "pantry".
- **Opening package:** no direct demand. Sell it through cold email and the Shift4 page, not SEO.

**Cash (Pye's strongest)**
- self ordering kiosk that takes cash
- restaurant kiosk that accepts cash / cash payment kiosk for restaurant
- can a kiosk give change?
- do self-order kiosks take cash?
- kiosk with bill recycler / cash recycler kiosk
- how do cash customers use a kiosk?
- is it legal to refuse cash at a restaurant? (some cities and states require
  accepting cash: NYC, Philadelphia, San Francisco, New Jersey, Massachusetts,
  Colorado and others. Check each before publishing)

**Shift4 / SkyTab**
- SkyTab kiosk / Shift4 Dine kiosk
- third party kiosk for SkyTab
- SkyTab kiosk integration / does SkyTab have a kiosk?
- Shift4 kiosk vs third party kiosk
- kiosk for Restaurant Manager / Harbortouch / POSitouch / Future POS / Focus POS

**SpotOn** (only after confirming integration)
- SpotOn kiosk / SpotOn kiosk alternatives / third party kiosk for SpotOn

**Works with my POS**
- restaurant kiosk that works with my POS
- add a kiosk without changing POS
- self-order kiosk integration with [POS]

**New restaurant opening**
- POS for a new restaurant / what POS do I need to open a restaurant
- restaurant opening checklist technology
- cheapest POS for a new restaurant / POS with free online ordering
- kiosk for a new restaurant

**Cost and value**
- how much does a self ordering kiosk cost
- restaurant kiosk monthly subscription / kiosk lease vs buy
- are kiosks worth it for small restaurants / do kiosks increase ticket size

**Hotel pantry**
- hotel pantry self checkout / hotel grab and go kiosk
- self pay kiosk for hotel market / hotel micro market kiosk
- Future POS hotel kiosk

## 6. Pages the new site needs

| Page | Main question it answers | Priority |
|---|---|---|
| Home | What is Pye, in one line, with POS names and cash | Now |
| Cash kiosk (C8) | Can a kiosk take cash and give change? | Now |
| Shift4 Dine / SkyTab | Will Pye work on my Shift4 POS? | 30 days |
| Integrations hub | Which POS does Pye work with? A plain list, only confirmed ones | 30 days |
| Opening package | What do I need to open a restaurant, and what does it cost? | 30 days |
| Kiosk models (one page each) | Èclair, Crème Lite Deluxe, Beignet, Crème Mini: specs as text, dimensions, cash yes/no | 30 days |
| Pricing / how it works | What does it cost per month, what is included, trial terms | 30 days (Jègil sets numbers) |
| Case studies | Proof with real numbers | 90 days |
| Hotel pantry | Self-pay kiosk for hotel grab and go | 90 days |
| Compare: Pye vs Shift4's own kiosk vs card-only kiosks | Honest table | 90 days |
| SpotOn | Only if integration confirmed | Hold |
| About | Who is behind Pye, where, since when (trust for AI and humans) | 30 days |

Each page: one H1, unique title and description, Organization + Product or
Service schema, a dated "Updated" line, 3 to 6 FAQs in plain text, facts as
text (not in images), one CTA.

## 7. Content ideas (first 10)

1. "Do self-order kiosks take cash? Yes, here is how" (bills only, change in bills)
2. "SkyTab is now Shift4 Dine. What it means for your kiosk"
3. "Shift4's own kiosk vs Pye on Shift4 Dine: honest comparison"
4. "Which cities and states require restaurants to accept cash" (checked list,
   dated; strong citation bait, update twice a year)
5. "Opening a restaurant in 2027: the tech checklist" (leads to the package)
6. "What a self-order kiosk really costs per month" (with Pye's real numbers)
7. "Cash guests at the kiosk: what happens to them on a card-only kiosk"
8. "Hotel pantry self checkout: how a 24/7 grab and go works" (after Holiday Inn)
9. Case study: Meadowlands Dunkin' (had 90 days before opening; never "Dunkin' uses Pye")
10. "Kiosk for Restaurant Manager, POSitouch, Harbortouch, Future POS" FAQ

Draft titles for the live site fixes:
- Home: "Pye Self-Order Kiosks | Take Cash, Run on Your POS"
- Èclair: "Èclair Countertop Cash Kiosk | Pye"
- Crème Lite Deluxe: "Crème Lite Deluxe Floor Kiosk, Cash and Card | Pye"
- Shift4 post: "Self-Order Kiosk for Shift4 Dine (SkyTab) | Pye"

## Open questions for Jègil

- Is SpotOn really integrated? (Sets whether we build that page.)
- Is Focus POS confirmed live, or just allowed by the ICP rule?
- Who controls mypyepos.com DNS and the WordPress login, for Search Console and
  the coin fix?
- Pricing he is happy to publish (even "from $X/month").
- 5 to 10 customers who would leave a review.

## Keyword research, round 2 (2026-12-08, free: Google autocomplete US + competitor pages)

[AC] = Google autocomplete suggests it (shows people search it, not how many).

- **Shift4 / SkyTab:** skytab kiosk [AC], skytab kiosk shift4 [AC], shift4 dine kiosk [AC], skytab self order kiosk [AC], skytab pos kiosk [AC], shift4 dine reviews [AC]
- **Cash:** self ordering kiosk that accept cash [AC], self ordering kiosk with cash [AC], self service kiosk with cash [AC], does kiosk accept cash [AC]
- **Cost:** self order kiosk price / cost [AC], self ordering kiosk for restaurants price [AC], toast kiosk price, square kiosk price [AC]
- **POS:** self order kiosk pos [AC], restaurant kiosk ordering system [AC], restaurant kiosk software [AC], kiosk pos system [AC]
- **QSR:** self order kiosk fast food [AC], self ordering kiosk for restaurants [AC], self ordering kiosk for cafe [AC]
- **Hotel:** micro market kiosks [AC]. "hotel pantry kiosk" and "self service kiosk hotel" are weak (check-in kiosks).
- **No demand (no suggestions):** cash kiosk restaurant, harbortouch kiosk, kiosk for small restaurant, hotel pantry kiosk.

**Competitor gap:** none of Grubbrr, Bite, SpotOn, Toast, Shift4 kiosk pages mention cash. Toast sends cash payers to the counter (QR receipt). Square users ask for cash in its forum. SpotOn's 7 FAQs: POS fit, labor, ticket size, ease of use.

**Shift4 sells its own kiosk** ("no upfront fees for merchants", their claim). Our SkyTab page must answer "why not Shift4's kiosk?" honestly, or it should not exist.

**First 3 pages:**
1. Self-order kiosk for Shift4 Dine (SkyTab): `skytab kiosk`, `shift4 dine kiosk`.
2. Self-ordering kiosk that takes cash (bills only): `self ordering kiosk that accept cash`.
3. How much does a restaurant kiosk cost: `self order kiosk price`. Harder (Otter, Menusifu, Chowbus own it). Needs real Pye prices; trial needs shipping or first month upfront.

**Buyer questions to answer:** works with SkyTab / vs Shift4's kiosk; takes cash?; cost; must I switch POS?; how orders reach the kitchen; ticket size; labor; ease for guests; best restaurant types; hotel grab-and-go.
