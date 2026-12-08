---
name: verify-before-writing
description: "Ahmed's rule - verify every claim before saying it, to Ahmed in chat or in any email/draft; live checks, not memory; no needless questions"
metadata:
  node_type: memory
  type: feedback
  originSessionId: fd214275-840b-4f75-b5d7-5a8e875c6ef3
  modified: 2026-12-08T07:32:04.985Z
---

Ahmed, 2026-12-07 (Tyler / Meta lists email): "har cheez ko verify karo phir likhna. Is baat pe main bahut zor deta hoon, isko rule bana lo." He also called my questions to Tyler "fazool" when I could answer them myself.

Ahmed, 2026-12-08, widened it: "ye ap rule add karlein to verify everything before u say it". It now covers everything I tell Ahmed in chat, not only drafts. Same day I had wrongly said "we have FTP access", and a check before the Tyler reply found the live form on mypyepos.com/ads/ would have failed (n8n CORS only allowed the Vercel origin).

**Why:** a wrong claim to Ahmed gets repeated to Jègil, partners and leads; a wrong number, broken link or false "it works" costs trust.
**How to apply:** before stating anything (status, counts, "it works", "it's live", access we have), check it live: load the page, run the request, read the file, test the path end to end from the real origin. If something can't be checked, say so plainly instead of asserting it. Before drafting, open every link and confirm formats from the vendor's own docs. Only ask what truly needs their input. Related: [[one-suggestion]], [[update-email-format]].
