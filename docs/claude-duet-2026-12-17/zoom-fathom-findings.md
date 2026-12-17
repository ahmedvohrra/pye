# Zoom Phone and Fathom findings (15 to 17 Dec 2026)

## Zoom Phone duplicate contacts

- Zoom's own help article (KB0063792): it matches callers on Phone or Mobile
  phone and says numbers without a country code "may match inconsistently".
- Calls dialed from a HubSpot record log to that record. Calls dialed in the
  Zoom app use a number lookup, which fails when the lead's phone has no +1.
- Every real lead with an "Auto Zoom Phone" duplicate was stored without +1.
  Once a duplicate exists, later calls go to the duplicate.
- About 91 Auto Zoom Phone contacts: 10 match 8 Meta leads, 4 match other
  contacts, about 18 are typos, the rest are numbers not in HubSpot.
- Only about 9,300 of 33,500 contacts with a phone start with "+".
- 66 Meta leads: 11 had +1; the other 55 convert cleanly.
- Test on 16 Dec: one Meta lead's phone set to +1 and its duplicate's call
  linked to the real lead. The duplicate contact was left (the connector cannot
  merge). Proof comes from the next real Zoom-app call to that lead.
- Zoom admin setting "Auto Create Contact" sits in Zoom admin > Marketplace >
  Zoom Phone for HubSpot > Configure (Jègil or Nick manage Zoom).

Still waiting on yes: +1 on the other 54 Meta leads, link the duplicates' calls,
merge duplicates in the web app, make the site form save +1, ask SDRs to dial
from HubSpot.

## Fathom

- Settings (16 Dec): auto-record all meetings, auto-share nothing, Zoom fully
  connected, HubSpot connected (syncs after external meetings), bot name
  "Ahmed's Fathom Notetaker", free trial of Premium. Fathom does read the work
  Outlook calendar.
- Tests 3 to 5 on 16 Dec were skipped by Fathom. They were solo calls (one
  person, or the host never started the meeting). Fathom records only
  meetings with outside invitees, where its owner is the host or attendee.
- The Fathom connector shows **0 recordings since 16 Dec** (checked 17 Dec
  07:40 UTC), so the 16 Dec 10 PM PKT demo was not recorded either. Likely
  reasons to check: the demo ran in Wilson's Zoom, not Ahmed's, and the bot
  may need admitting from the waiting room.
- Demos run in other people's Zoom rooms, so recording every demo needs each
  host (Jègil, the SDRs) to run their own free Fathom with HubSpot connected.
