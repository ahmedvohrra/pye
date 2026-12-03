---
name: job-check-every-batch
description: "Every new lead batch gets a LinkedIn \"still in this job\" check before it is shown, sheeted or uploaded (Ahmed 2026-12-02)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 42b51bf2-fcd3-438f-8c13-4bac8c311529
  modified: 2026-12-02T16:57:58.624Z
---

Jègil caught a lead (Church's CIO Ahnaf Ali) whose job ended Mar 2026; our email check passed because the mailbox stayed open. The LinkedIn job check (pipeline/linkedin_job_check.py, Apify harvestapi~linkedin-profile-scraper, ~$0.004/profile) found 48 of 253 had left. Ahmed: "this should have been done automatically".

**Why:** email verification only proves the mailbox accepts mail, not that the person still works there; stale contacts embarrass us with the client.
**How to apply:** make the job check a default step after any Leads Finder / Apollo-style person pull, before verifying emails or sharing a list. Quote its cost inside the same spend ask as the pull (e.g. "pull $0.30 + job check $0.40 + verify ~N credits"), per [[ask-before-each-spend]]. Drop or flag "left" rows; mine the "now at X" movers as new leads.
