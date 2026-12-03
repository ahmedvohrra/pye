---
name: send-only-on-explicit-yes
description: "Never send a lead email unless Ahmed said \"send\" to that exact text in his latest messages; \"do the followups\" is not a yes"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 6b4db3b3-4eb2-4112-8f0f-5e9257f0b0ed
  modified: 2026-12-01T17:06:16.304Z
---

Send a lead email only after Ahmed has seen the exact final text in the current exchange and said send (yes / bhejo / send) to it. "baki followups karnay hain", "get back to followups", "do the rest" mean draft and show, not send. Drafts shown hours earlier do not count once he has moved on to other things.

**Why:** On 1 Dec 2026 I read "okay iskay baad baki followups karnay hain" as approval and sent two bumps (Manny's, Luxe) he had not approved. He: "i didnt approve anything dikha tou pehlay".

**How to apply:** Before any `send_followups.py --send`, re-show the exact words for each email in the same reply that asks for the go-ahead, and wait for an explicit yes. When in doubt, show, don't send. Related: [[show-data-not-advice]].
