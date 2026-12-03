---
name: reports-to-mypyepos
description: All Pye reports go to ahmed.vohra@mypyepos.com (not ahmedarkham@gmail.com) since 2026-12-02; that mailbox is internal only
metadata:
  node_type: memory
  type: feedback
  originSessionId: fd214275-840b-4f75-b5d7-5a8e875c6ef3
  modified: 2026-12-02T10:50:11.830Z
---

Since 2026-12-02 every Pye report (daily replies digest, weekly runway, weekly client update draft, FDD sweep, Postmark DMARC digests, n8n trial-form alerts, cc on forwarded replies) goes to **ahmed.vohra@mypyepos.com**. It replaces ahmedarkham@gmail.com as the "Ahmed only" report address. Gmail is still the *sender* (Gmail connector / n8n SMTP credential).

ahmed.vohra@mypyepos.com was removed from Instantly and its warmup turned off: it is for internal communication only, never cold email (also: never use mypyepos.com for cold email).

**Why:** Ahmed wants work reports in his work inbox.
**How to apply:** any new report or scheduled task emails ahmed.vohra@mypyepos.com only. Inbox placement tests (ahmedarkham+pt-…@gmail.com) stay on Gmail. Still never email Jègil, clients or leads.
