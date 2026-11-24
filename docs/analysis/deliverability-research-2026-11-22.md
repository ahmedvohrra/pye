# Deliverability research, 2026-11-22

Setup checked: 6 Microsoft 365 mailboxes (GoDaddy-resold), trypye.com and getpye.com, 25/day each,
~150/day total, warmup on, plain text, no link in touch 1. Seed test (16 seeds): Google Workspace 99%,
Gmail 94%, Outlook 81%. Bounce 0.5%. pyekiosks.com held.

Source grading: **[P]** primary (Microsoft, Google, SURBL, Apache, vendor's own price page),
**[V]** vendor blog with a product to sell (treat as directional), **[W]** weak or anecdotal.

## Live DNS check (run today, free, public DNS)

| Domain | SPF | DMARC | MX | SURBL multi |
|---|---|---|---|---|
| trypye.com | `include:secureserver.net -all` | p=quarantine, rua to onsecureserver.net | M365 | not listed |
| getpye.com | same | same | M365 | not listed |
| pyekiosks.com | same | same | M365 | **127.0.0.64 = ABUSE** |

- `secureserver.net` expands to `spf-0.secureserver.net`: about 20 GoDaddy hosting ranges (/24s and a /19)
  plus `include:spf.protection.outlook.com`. So SPF does pass for M365 mail, but it also authorises every
  GoDaddy shared-hosting customer's IPs to send as our domains. Spoofing exposure, not a placement problem.
- DKIM: `selector1._domainkey.trypye.com` points at `...netorgft21132216.e-v1.dkim.mail.microsoft`.
  "NETORGFT" is GoDaddy's tenant naming. The CNAME exists; whether signing is switched on must be
  confirmed from a received header (`dkim=pass header.d=trypye.com`).

## Ranked actions (impact for our setup, cost)

1. **Repoint DMARC `rua` to a reader we can see.** Free (Postmark weekly digests). One TXT edit per
   domain. Today we are blind to auth failures and to anyone spoofing us from GoDaddy hosting IPs. Do first.
2. **Confirm DKIM signs as our domain** with one mail-tester.com run per domain (free, 3/day). If it
   shows `d=*.onmicrosoft.com`, enable DKIM in the tenant. Free.
3. **Keep pyekiosks.com out of every message**, including signatures, unsubscribe footers and any
   domain mention in body text. SURBL checks domains found in the body, not the sender. Free.
4. **Open tracking off, or a custom tracking domain per sending domain** (`inst` CNAME to
   `prox.itrackly.com`). Shared tracking domains carry other senders' reputation. Free.
5. **Hold 25/day per mailbox. Scale by adding mailboxes, not volume.** Every source lands at 20 to 50.
   We are already at the safe end. Free.
6. **Measure Outlook placement properly before buying anything.** 16 seeds is too few: 81% is about 3
   seeds. Use GlockApps' 2 free credits (larger Microsoft seed set) on one mailbox per domain. Free.
7. **Pilot 2 to 3 mailboxes outside GoDaddy** (direct Microsoft 365 or Google Workspace) on a fresh
   domain, same copy, and compare reply rate on Microsoft-hosted recipients. Costs money: ask first.
   Evidence that GoDaddy resale itself hurts placement is weak (see section 1), so treat it as a test.
8. **Tighten SPF to `v=spf1 include:spf.protection.outlook.com -all`** only if nothing else on GoDaddy
   (website forms, GoDaddy Email Marketing) sends as these domains. Security hygiene. Low placement impact.
9. **pyekiosks.com: submit one removal via the SURBL lookup form, then wait.** Do not reuse it for
   sending or links until a DNS check shows it clear. Plan on it never coming back.

## 1. GoDaddy-resold Microsoft 365

**What is true**
- GoDaddy resells Microsoft 365; outbound mail still leaves through Exchange Online Protection, the
  same outbound pools as direct M365. MX is `*.mail.protection.outlook.com`. Spam-scored outbound goes
  to Microsoft's high-risk delivery pool for every tenant, GoDaddy or not.
  [P] [Microsoft: outbound delivery pools](https://learn.microsoft.com/en-us/defender-office-365/outbound-spam-high-risk-delivery-pool-about),
  [P] [Microsoft: outbound spam protection](https://learn.microsoft.com/en-us/defender-office-365/outbound-spam-protection-about)
- Exceeding Microsoft's outbound limits gets the mailbox blocked (`550 5.1.8 bad outbound sender`),
  and with GoDaddy the unblock is done in GoDaddy's console and can take up to 24 h.
  [P] [GoDaddy: unblock my Microsoft 365 email](https://www.godaddy.com/en/help/unblock-my-microsoft-365-email-40359)
- GoDaddy controls tenant admin. SMTP AUTH is toggled in GoDaddy's admin, not Microsoft's, which is why
  GoDaddy mailboxes disconnect from Instantly.
  [V] [Instantly help: Office 365 disconnects](https://help.instantly.ai/en/articles/6532444-why-do-my-microsoft-office-365-accounts-get-disconnected-and-how-to-fix-it-smtp-disabled)
- Leaving GoDaddy means "defederation", a documented but fiddly move; mail does not always migrate.
  [P] [Microsoft: GoDaddy defederation](https://learn.microsoft.com/en-us/microsoft-365/admin/get-help-with-domains/godaddy-defederation-process?view=o365-worldwide)
- Microsoft's 2,000/day per-mailbox external limit was cancelled; the tenant limit (TERRL) remains.
  Irrelevant at 25/day. [P] [Microsoft Exchange blog](https://techcommunity.microsoft.com/blog/exchange/exchange-online-canceling-the-mailbox-external-recipient-rate-limit/4483498)

**What is not proven.** I found no primary or measured source showing GoDaddy-resold tenants place worse
than direct M365. Claims that they do come from vendors selling replacement inboxes
([V] [Prospeo](https://prospeo.io/s/godaddy-email-going-to-spam), [V] [Palisade](https://www.palisade.email/email-deliverability/why-is-godaddy-email-blocked)).
The real GoDaddy costs are control: no Defender portal, SMTP toggles in GoDaddy, DMARC reports going
to GoDaddy by default, and a very wide SPF.

**What practitioners recommend:** split inboxes across Google Workspace and Microsoft and match sender
to recipient host. One vendor test claims Microsoft-to-Outlook 89% vs Google-to-Outlook 78%.
[V] [Puzzle Inbox 2026 comparison](https://puzzleinbox.com/blog/cold-email-microsoft-365-vs-google-workspace-2026),
[V] [Smartlead](https://smartlead.ai/blog/google-workspace-vs-office-365-for-cold-emailing),
[V] [EmailBison](https://emailbison.com/blogs/google-workspace-vs-microsoft-365). All sell inboxes or sequencers.

**Cost per mailbox (US, per month)**

| Option | Price | Source |
|---|---|---|
| Google Workspace Business Starter | $7.00 annual commitment (flexible not shown on page) | [P] [workspace.google.com/pricing](https://workspace.google.com/pricing) |
| Exchange Online Plan 1 (direct Microsoft) | $4.00, annual | [P] [Microsoft plan compare](https://www.microsoft.com/en-us/microsoft-365/exchange/compare-microsoft-exchange-online-plans) |
| Microsoft 365 Business Basic (direct) | $6.00 or $7.00, Microsoft pages disagree | [P] same site |
| GoDaddy M365 Email Essentials | intro about $1.99, renews about $7.99 | [W] [whtop listing](https://www.whtop.com/plans/godaddy.com/63512), check GoDaddy cart |

Exchange Online Plan 1 is the cheapest clean Microsoft option and supports SMTP AUTH for Instantly.

## 2. Outlook and Microsoft placement, 2025 to 2026

- **May 2025 rules** apply to Outlook.com, Hotmail and Live consumer addresses for senders over
  **5,000/day**: SPF pass, DKIM pass, DMARC at least p=none aligned. Non-compliant mail goes to Junk,
  rejection (`550 5.7.515`) later on an unannounced date. Also asked: valid From/Reply-To, working
  unsubscribe, list hygiene. We are at 150/day, so out of scope, and we already comply.
  [P] [Microsoft announcement](https://techcommunity.microsoft.com/blog/microsoft-defender-for-office-365/strengthening-email-ecosystem-outlook%E2%80%99s-new-requirements-for-high%E2%80%90volume-senders/4399730)
- **Most restaurant owners on "Outlook" are Microsoft 365 business tenants or GoDaddy mail, not
  Outlook.com.** Those are filtered by EOP plus each tenant's own policy, which seed tests sample poorly.
- **What lowers Outlook placement** (mostly [V], directional): new domains, tracking pixels and shared
  tracking domains, links in first touch, volume spikes, low reply rate, complaints. Vendor data shows
  Microsoft placement fell sharply in 2025 for everyone, so part of our 81% is market-wide.
  [V] [Something Inc playbook](https://somethinginc.com/blog/cold-email-deliverability-playbook-2026/),
  [V] [Instantly on tracking pixels](https://instantly.ai/blog/email-tracking-and-deliverability-why-tracking-pixels-can-hurt-your-inbox-placement/)
- **How to improve:** full alignment (done), no tracking, plain text (done), steady low volume (done),
  more replies (best signal), sender matched to recipient host (needs a pilot).

## 3. SURBL

- **Who uses it.** Confirmed: Apache SpamAssassin (rule `URIBL_ABUSE_SURBL`, bit 64 on multi.surbl.org),
  and through SpamAssassin most cPanel and web-host mail filters, plus milters for Postfix, Exim,
  Sendmail, qmail and Exchange. [P] [SURBL FAQ](https://surbl.org/faqs),
  [P] [Apache bug 7279](https://bz.apache.org/SpamAssassin/show_bug.cgi?id=7279)
- **Not confirmed:** Barracuda, Proofpoint and Mimecast document their own URL reputation engines;
  none names SURBL publicly. Barracuda's intent analysis does run real-time URL blocklist DNS lookups.
  [P] [Barracuda intent analysis](https://documentation.campus.barracuda.com/wiki/spaces/EGD/pages/2851315/Intent+Analysis+-+Inbound+Mail).
  SURBL also sells commercial feeds, so unnamed vendors may use it.
- **What ABUSE is:** general abuse sites plus data from security, ISP and ESP communities, largely
  SURBL's own research. No published expiry. [P] [SURBL lists](https://surbl.org/lists)
- **Delisting:** only through the lookup page's removal form. No published timeline. Practitioner
  reports range from days to weeks of silence, and denials when the cause persists.
  [W] [SURBL discuss 2018](https://lists.surbl.org/pipermail/discuss/2018-February/006046.html),
  [V] [Suped](https://www.suped.com/learn/blocklists/how-can-i-get-a-quick-response-for-a-surbl-delisting),
  [V] [GlockApps](https://glockapps.com/blog/is-your-domain-listed-on-surbl/)
- **Check for free any time:** `nslookup pyekiosks.com.multi.surbl.org` (127.0.0.64 = ABUSE; no answer =
  clear). Also check trypye.com and getpye.com weekly.

## 4. Free or cheap testing

| Tool | What it gives | Price (vendor page where possible) | DNS change |
|---|---|---|---|
| mail-tester.com | SpamAssassin score, SPF/DKIM/DMARC, blocklists incl. SURBL | Free web tests (3/day per [W] third parties); paid 50 tests $10/mo or 10 tests $5 one-off [P] [manager page](https://www.mail-tester.com/manager/) | None |
| GlockApps | Inbox vs spam by provider, larger Microsoft seed set | Free plan: 2 test credits, DMARC up to 10,000 msgs; Essential $59/mo [P] [pricing](https://glockapps.com/pricing) | None for tests; rua for DMARC |
| MXToolbox | Blocklist, SPF, DMARC lookups | Free lookups | None |
| Google Postmaster Tools v2 | Gmail spam rate, compliance status | Free. v2 dropped domain and IP reputation [P] [Google](https://support.google.com/mail/answer/16594218). Little data at our volume | TXT verify record |
| Microsoft SNDS | IP data for Outlook.com consumer traffic | Free, but **useless for us**: IP-owner only, shared M365 IPs are Microsoft's, and it excludes M365 business mail [V] [Suped](https://www.suped.com/learn/email-deliverability/does-microsoft-snds-monitor-reputation-for-office-365-hosted-domains) | n/a |
| Postmark DMARC Digests | Weekly emailed DMARC summary | Free weekly; paid dashboard about $14/mo/domain [V] [Suped compare](https://www.suped.com/compare/best-free-dmarc-weekly-digests-by-postmark-alternatives) | Change `rua=` to the Postmark address |
| dmarcian | DMARC dashboard | Free personal tier about 1,250 msgs/mo [W] one source | Change `rua=` |
| EasyDMARC | DMARC dashboard | Free tier reported as removed; sources conflict [W] | Change `rua=` |

DMARC change (example, keep p=quarantine): `v=DMARC1; p=quarantine; adkim=r; aspf=r; rua=mailto:<reader address>`.
GoDaddy's onsecureserver.net address can be kept alongside, comma separated.

## 5. Levers ranked by impact at ~150/day

1. **List quality and fit.** Bounces and complaints drive reputation more than any setting. Bounce 0.5%
   is good; keep verification on every upload. Google's thresholds: spam rate under 0.1%, never 0.3%.
   [P] [Google sender guidelines](https://support.google.com/a/answer/81126)
2. **Reply rate.** Replies are the strongest positive signal at mailbox providers. 3% on good lists is
   healthy; segments with near-zero replies hurt the mailbox that sends them. [V] most guides
3. **No links or tracking in touch 1, open tracking off.** Pixels and shared tracking domains are the
   most cited avoidable cause of Outlook junking. [V] Instantly, Snov.io, SyncGTM
4. **Volume per mailbox: 20 to 30 cold/day, slow ramp.** Instantly's own guidance about 30, Snov.io
   30 to 40. We are at 25. [V] [Instantly slow ramp](https://instantly.ai/blog/what-is-slow-ramp-warmup)
5. **Authentication and alignment.** Table stakes, done; DKIM signing still to confirm (action 2).
6. **Sender-to-recipient host matching.** Plausible, vendor-measured only. Test before paying.
7. **Domain age.** Older custom domains opened about 31% vs 21% under three years in one study of
   1,785 domains. Our sending domains are young; nothing to do but keep them clean.
   [V] BuzzStream via [Digital Bloom](https://thedigitalbloom.com/learn/bb2b-email-deliverability-benchmarks-2025/)
8. **Warmup.** Keep it on at modest volume. No independent evidence it lifts placement on its own;
   it mainly protects against sudden drops. [V]
9. **Sending window.** Recipient business hours, weekdays. Small effect, no strong evidence. [W]

## Gaps

- No independent study isolates GoDaddy-resold vs direct M365 placement.
- No SURBL ABUSE delisting time data beyond anecdotes.
- Seed tests (ours and vendors') under-sample M365 business tenants, where most restaurant owners sit.
