---
name: pye-seo
description: Use for any Pye SEO, AEO or GEO work - auditing a Pye page, planning or writing a page meant to rank or be cited by ChatGPT, Claude, Perplexity, Gemini or Google AI Mode, keyword research, Search Console or Bing Webmaster checks, the monthly AI-visibility check, or judging an SEO/GEO tool, MCP server or vendor claim. Also when asked "why doesn't Pye show up on Google/ChatGPT".
---

# Pye SEO, AEO and GEO

How to do search work for Pye (self-ordering kiosks on the restaurant's existing
POS, strongest on Shift4 Dine / SkyTab, takes cash in bills). Evidence checked
2026-12-07. Full plan and keyword data: `docs/drafts/seo-aeo-geo-plan.md`.
Short plan for Jègil: Google Doc "Pye: Google & AI Search Engine Plan"
(id `1A91UK3adiiGowRKK_BOJSGHjkhfEa4Q1mQ80bktf9sw`).

## Rules that come first

- **No edits to a live page without Jègil's yes.** Write the fix into the plan
  doc or chat, wait. Live copy of the Restaurant Growth Platform page is in
  `site-drafts/rgp-live/` (git-ignored: `track-visitor.php` holds a DB password).
- **Plan in chat before writing files. One file per task.**
- **Never spend without a fresh yes**: paid APIs, DataForSEO, Ahrefs, Semrush,
  AI API runs for tracking.
- **Facts a page may state:** cash is **bills only**, no coins. Trial needs
  shipping or first month paid **upfront**: never "free", "$0 today", "no upfront
  cost". Reviews: only the 6 in `docs/TESTIMONIALS.md` (best: Boys Burgers on
  SkyTab). No result numbers without a named customer behind them. No em-dashes
  in client-facing copy.

## What actually works (and what does not)

| Claim | Strength | Source |
|---|---|---|
| Each engine has its own source. Claude: Brave + Claude-SearchBot. ChatGPT: own index ("Labrador"), Bing no longer the main source. Perplexity: own index. Gemini / AI Mode: normal Google ranking | Medium to strong | simonwillison.net 2025-03-21; support.claude.com/en/articles/8896518 (2026-11-04); peec.ai (vendor) 2026-09-04; research.perplexity.ai; Google AI optimization guide 2026-05-15 |
| So be indexed in Google, Bing **and Brave**. Allow Googlebot, Bingbot, OAI-SearchBot, PerplexityBot, Claude-SearchBot, Claude-User | Strong | same |
| Google: GEO/AEO "is still SEO". No llms.txt, chunking or special markup needed | Strong | developers.google.com/search/docs/fundamentals/ai-optimization-guide 2026-05-15 |
| Google spam policy now covers manipulating AI answers. A page per query variation = scaled content abuse. Fake mentions do not help | Strong | developers.google.com/search/docs/essentials/spam-policies |
| Small B2B firms: 0 of 54 unbranded answers named any of 30 firms. Engines filled answers with big brands and third-party lists (G2, Forbes) | Medium (small sample, vendor, but a null result) | spotlightonstartups.com 2026-08-25 |
| Brand mentions on other sites correlate 0.664 with AI Overview mentions; backlinks 0.218 | Strong data, correlation only | ahrefs.com 2025-05 |
| Adding schema did not raise AI citations (1,885 pages vs 4,000 control) | Strong for already-cited pages | ahrefs.com/blog/schema-ai-citations 2026-05-11 |
| AI engines cite slightly fresher pages than Google (~26%), but cited pages are still 2-3 years old | Medium | Ahrefs, 17M URLs, 2026 |
| "Best X" lists were ~44% of ChatGPT citations (Dec 2025 data); Seer saw them fall 30% in Jan 2026 as G2/Capterra/Reddit rose | Unresolved | Ahrefs; seerinteractive.com 2026-02 |
| llms.txt: 97% of files got zero requests | Strong | Ahrefs 2026 |
| FAQ rich results deprecated 2026-05-07 | Medium | searchengineland.com |
| Stats, quotes and sources lifted visibility up to 40% | Lab test, old engines; did not predict citation for small brands | Aggarwal et al., KDD 2024 |

**What this means for Pye, in order of payoff:**
1. Get named on other trusted sites: Shift4 marketplace listing, G2 / Capterra /
   Google reviews from the 6 real customers, honest inclusion in "best kiosk"
   roundups, one trade-press story. This is the main lever for a small brand.
2. One honest page per real buyer question (first: "Self-order kiosk for Shift4
   Dine (SkyTab)"). Never a farm of near-copies (city pages, POS-name swaps).
3. Fix wrong facts everywhere (coins, "Skift4", FREE banner, unnamed stats).
4. Normal technical SEO: indexable, own title per page, sitemap, fast, internal
   links. Schema only where it matches visible text, for Google rich results.

## Keywords (US, Keyword Planner, run 2026-12-05)

Best: `skytab kiosk / shift4 kiosk` (10-100, low competition), `shift4 dine`
(100-1K, rising), `skytab pos` (1K-10K). Good: `kiosk self service`,
`kiosk cost`, `self payment kiosk`, `fast food kiosk`, `toast kiosk`,
`square kiosk`. Hard: `self ordering kiosk`, `restaurant kiosk`. Later:
`micro market kiosk` (hotels). Cash is barely searched by name: use it as the
selling point on every page, not as a target keyword. Planner shows ranges only
(no ad spend) and resets location to Pakistan: set United States every time.

## Page checklist (audit or new page)

1. Title: main keyword first, under ~60 chars, unique per page.
2. Meta description: what it is + POS + one proof, under ~155 chars.
3. One H1 with the keyword; H2s answer real questions in plain words.
4. First 2 sentences answer the page's question directly (extractable).
5. Facts match the rules above. Every number has a named source.
6. Alt text on every meaningful image; no `<button href>`; links that go somewhere.
7. Canonical, Open Graph, `lang`, not `noindex` (Vercel drafts are noindex on purpose).
8. Schema (Organization, Product, Review from real reviews, BreadcrumbList)
   only if it matches visible text. Validate with URL Inspection
   `richResultsResult` or the Rich Results Test by hand.
9. In the sitemap; linked from at least one other page.
10. After it goes live: IndexNow ping, URL Inspection, add to the AI check prompts.

## Tools (free first)

| Tool | Use | Notes |
|---|---|---|
| Google Search Console + API | queries, pages, index status (URL Inspection 2,000/day), sitemaps, **Generative AI report** (AI Overviews / AI Mode clicks) | OAuth `webmasters.readonly`. Verify via GA tag G-JE3C8576BL or DNS |
| AminForou/mcp-gsc | GSC inside Claude | MIT, ~2.4k stars. Self-host, read-only; never set `GSC_ALLOW_DESTRUCTIVE` |
| Bing Webmaster + API | Bing queries, URL submit; **AI Performance** report (Copilot citations, UI only) | Import sites from GSC. One API key per user |
| IndexNow | push changed URLs to Bing/Yandex | key file at site root. Google does not use it |
| PageSpeed Insights API | Lighthouse, Core Web Vitals | Cloud key, no billing account |
| google-analytics-mcp (official) | GA4 data | add AI channel group (below) |
| DataForSEO MCP | keyword volumes, SERPs | paid, $50 minimum. Ask first. Skip Ahrefs/Semrush |

**Never:** Google Indexing API for normal pages (jobs/livestreams only; access
can be revoked). Hosted "one-click" GSC MCPs (they hold our Google login).
Ryze-AI-Adgent/open-seo-mcp-claude-skills (inflated stars, sales funnel).
AgriciDaniel/claude-seo (heavy scripts + hooks), zubair-trabzada/geo-seo-claude
(`curl | bash`, spoofs bot user agents). Base skills we trust:
coreyhaines31/marketingskills `seo-audit`, `ai-seo`, `schema` (markdown only).

## Weekly routine (once GSC is set up)

1. GSC: this 7 days vs last 7, pages and queries losing clicks.
2. URL Inspection on key pages: indexed? rich result ok?
3. PageSpeed on each page template after any change.
4. Bing AI Performance: read by hand.
5. Report numbers + findings only, sent to ahmed.vohra@mypyepos.com.

## Monthly AI-visibility check

- 20 buyer prompts x 2-3 wordings each, fixed list (keep in
  `docs/analysis/ai-visibility-prompts.md` when created). Examples: "best
  self-ordering kiosk for SkyTab", "kiosk for restaurant that accepts cash",
  "how much does a restaurant kiosk cost".
- By hand, logged out, US: ChatGPT, Perplexity, Google AI Mode, Claude. 3 runs
  each. Never script consumer chat apps (OpenAI ToS forbids it).
- Optional API runs (OpenAI / Claude web search ~$10 per 1,000 calls; Gemini
  Flash-Lite grounded has a free tier): trend line only, API answers match the
  app only 16-23% of the time. Spend needs a yes.
- Log per run: date, engine, method, prompt, Pye named (y/n), Pye URL cited,
  competitors named, cited URLs. Report **visibility %** (share of runs naming
  Pye), never a position. Treat a change as real only if it holds 2-3 months
  (margin ~±5-10 points).
- Also run each prompt with "Pye" in it: checks the engines describe Pye correctly.

## GA4 attribution

The AI Assistant default channel misses some ChatGPT traffic. Add a custom
channel above Referral matching source
`chatgpt\.com|chat\.openai\.com|perplexity\.ai|claude\.ai|gemini\.google\.com|copilot`.
App traffic still lands in Direct, so add "How did you hear about us?" with an
"AI assistant" option to the demo form.

## Argue against yourself before recommending

Correlation is not cause (big brands get cited because they are big). Studies
disagree and many come from vendors selling trackers. Owners may ask their POS
rep, not Google: the Shift4 marketplace and dealer route can beat content.
Before any recommendation, say what would make it wrong.
