---
name: apify-phone-chain
description: "Apify chain that found a correct owner mobile (Parakeet Cafe, 10 Dec 2026); candidate Lusha/SignalHire replacement, not yet benchmarked"
metadata:
  node_type: memory
  type: project
  originSessionId: 6b4db3b3-4eb2-4112-8f0f-5e9257f0b0ed
  modified: 2026-12-10T06:49:26.185Z
---

Ahmed wants an Apify actor to replace Lusha and SignalHire for phone lookups. Test on 2026-12-10 (Jonathan Goldwasser, Parakeet Cafe):

- Worked: harvestapi/linkedin-profile-search-by-name (name -> LinkedIn URL, ~$0.004/page, mode "Short") then parvenu/mobile-phone-enrichment (input `linkedinUrl`, $0.20 per result). The mobile it returned matched one of the numbers Ahmed already had.
- Missed: x_guru/linkedin-phone-number-finder, b2bsearch/linkedin-to-phone (profile known, no phone), b2bdata/email-phone-finder, braveleads Apollo-style finder (person not in its DB), lead_king/contact-enrichment (provider down), nabeelbaghoor/contact-enrichment-api (needs its own outside API key).
- One hit is not a hit rate. Ahmed said "not now" to a 10-lead benchmark (~$2.20).

**Why:** cut paid-tool subscriptions; Apify is already funded.
**How to apply:** for a single warm lead's phone, use this chain after a spend yes. Before calling it a replacement, run the 10-lead benchmark on leads with known numbers. Personal mobiles stay warm-use only, never on the SDR cold list. Related: [[ask-before-each-spend]], [[lusha-account]], [[signalhire-account]].
