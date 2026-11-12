# Canada pilot: where it stands

Draft, 2026-11-06. 20 cities scanned, counts final.
Nothing here has been sent, uploaded or paid for. Quebec is skipped (French
language law). Lead files live in scratch until Ahmed approves moving them in.

## Verdict

Canada is workable but slow and small. Free sources give roughly one usable
lead per 250 venues. The pool is enough for a pilot, not a channel. Do not
send a single email before a Canadian lawyer signs off on the consent basis
below.

## The law (CASL)

- Cold B2B email needs consent. The route we can use is **implied consent
  under s.10(9)(b)**: the address is conspicuously published, the page carries
  no "no unsolicited email" statement, and the message is relevant to the
  recipient's business role.
- **s.13 puts the burden of proof on us.** We must be able to show, per
  address, where it was published, when we saw it, and that no notice was on
  the page. This is why provenance was built (commit d05263f).
- Every message needs sender identification and a working unsubscribe that
  lasts 60 days and is honoured within 10 business days (s.6, s.11).
- Penalty: up to $10M per violation for a company.
- Not verified: the CRTC FAQ and the CompuFinder decision both returned 403.
  Whether s.10(9)(a) (business relationship) could also apply is unclear.
  **This is why a lawyer is needed before sending.**

What counts as a clean lead here:
- email found on the business's own site (`email_context` starts `site:`)
- `email_page_notice` is `none`
- never from a paid people database (Apollo etc.): no publication proof
- not a wrong-team inbox (support, careers, franchising, investor, events,
  catering, fundraising, accessibility, no-reply, leasing, sales...)
- not a Quebec operator (the Ottawa box includes Gatineau; excluded by
  postal code, province tag and city)

## Sources and what they gave

| Source | Result |
|---|---|
| OSM venues, 20 cities outside Quebec | about 35,000 venues, 6,500 sites scanned |
| Vancouver city business licences | confirmed store counts for a few operators |
| Regional chain sites (brand tags in OSM) | ~14 good leads |
| Richmond, Toronto licence data | not usable (no open data / no eating category) |
| Site's own locations page (postal codes) | store count for sites OSM shows at 1 or 2 venues |
| OSM whole provinces (8, no QC; PE failed) | about 61,000 venues, province-wide store counts |

**Store count from the site itself.** OSM only maps some branches, so many
real multi-unit operators showed as 1 or 2 venues. For every site with a clean
email we read the homepage and its locations links and counted distinct
Canadian postal codes. The codes are stored in `units_evidence` so any claim can
be checked. Filters: a code that appears on 4+ different sites is template
junk and dropped; placeholder codes (`1A1`, `0A0`) and mirrored strings
(`B2B 2B2`) are dropped; a site whose codes are mostly Quebec (G, H, J) is
excluded. Sites listing 15+ codes are often delivery-area lists and need a
look before sending.

OSM email coverage by province: BC 4.6%, AB 4.8%, ON 2.1%. OSM is a seed for
finding websites, not a lead list.

## Leads so far

| Batch | Usable |
|---|---|
| Metro Vancouver independents | 29 |
| Calgary + Edmonton | 20 |
| Regional chains + retried sites | 13 |
| 36 more cities (GTA, Ottawa, Winnipeg, Atlantic...) | 54 |
| Province-wide store counts | 18 |
| Name match for chains with no site in OSM (hand-checked) | 24 |
| Store count from the site's own locations page | 111 |
| **Total** | **267** |

All Canada emails extracted, run through `icp_rule.verdict` (SpotOn not
counted, US only): 2,584 emails, 447 ICP pass, 513 fail, 1,624 unknown (no
POS seen, under 3 units). The 267 is the ICP-pass set after CASL, inbox and
Quebec filters. MillionVerifier, 2026-11-06: 156 ok, 73 catch_all, 19
unknown, 19 invalid. So 156 are safe to send now, 229 if catch_all is
accepted the way the US list accepts it.

List: scratch `van/canada_leads_final.csv`, to move into `data/` on approval.

Deduped by domain and email. Hand-dropped: no-reply, leasing, sales,
guest-service, events, investor and webdev inboxes, colleges, and one
email that belonged to another company (Time Out).

## Findings worth knowing

- **Shift4 is almost absent in Canada.** 2 SkyTab sites in about 3,000 scanned
  in Alberta, none in Metro Vancouver. Nearly every Canadian lead passes on
  unit count, not POS. SpotOn is US only.
- **Big chains hide decision makers.** Earls, White Spot, Joey, Blenz only
  publish guest-service or events inboxes. Reaching ops people there needs a
  paid database, which then fails the CASL publication test anyway.
- **Most 3+ unit operators are franchisees**, and their own emails are not
  published. Same wall as the US FDD work.

## Before any Canada send

1. Lawyer review of the s.10(9)(b) basis and our provenance record.
2. A separate Instantly campaign, never mixed with US leads.
3. CASL footer: legal name, mailing address, unsubscribe.
4. A Canada sequence. The pool has passed 50, so this can be written now.
5. Move the lead list from scratch into `data/` with provenance columns intact.
