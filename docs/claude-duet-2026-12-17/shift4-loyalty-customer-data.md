# Kiosk customer data into Shift4 / SkyTab loyalty (research, 17 Dec 2026)

Ask: get kiosk customers' name, phone and email into the restaurant's Shift4
POS (SkyTab / Shift4 Dine) and loyalty automatically. Shift4 told Jègil there is
no API for loyalty data. Pye's backend only has a manual CSV export today.

## Findings (Shift4 help center and developer docs, read 17 Dec)

- Pye is a Shift4 Marketplace app and uses the Menu Manager online menu, so
  kiosk orders likely post through the Marketplace Online Ordering API.
- An Online Ordering V3 order carries contact info (name, phone, email) and a
  `loyalty.memberGuid` field plus rewards.
- Workstation setting **Manager > Settings > Business > Marketplace > "Save
  Customers"**: online orders then save a customer record keyed by email. The
  docs don't say whether third-party partners like a kiosk are covered, so it
  needs a test.
- Customer Hub's customer database imports CSV / TSV / XLS (batches of 100) and
  exports too.
- Two loyalty products: legacy Loyalty (phone based, members added at the
  Workstation or by hand in Customer Hub) and the new Shift4 Loyalty (pilot
  only; online ordering supports lookup and points).
- The POS customers API is read only.
- Open Loyalty Platform (third-party loyalty providers build endpoints Shift4
  calls) is a big build plus certification.
- Third-party loyalty apps on the Marketplace exist (LoyaltyMatch, MemberZone,
  Paytronix, Como and others); some don't support online orders.
- Customer Hub terms ban robots or scripts and access from outside the US
  without written consent, so automating the import in a browser is not
  allowed without Shift4's OK.
- Ignore shift4-dev-portal.vercel.app: an unofficial look-alike.

## Recommendation

1. Test the "Save Customers" setting and make sure Pye sends the customer's
   email on each order.
2. Ask Shift4's partner team how a Marketplace partner attaches `memberGuid`
   (Shift4 Loyalty), and whether legacy loyalty can be attached.
3. Fallback: weekly CSV export from Pye, imported into Customer Hub by
   restaurant staff.

A short WhatsApp message for Jègil was drafted in chat; nothing was sent.

## Open

- Which loyalty product the client uses.
- Whether Pye sends contact info or email on orders today.
