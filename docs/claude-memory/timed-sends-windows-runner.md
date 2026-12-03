---
name: timed-sends-windows-runner
description: "Schedule approved lead replies with send_after + Windows task \"Pye send due replies\"; never background sleep or Claude scheduled tasks"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 6b4db3b3-4eb2-4112-8f0f-5e9257f0b0ed
  modified: 2026-12-03T06:53:57.589Z
---

To send an approved reply at a later time: add `'send_after': 'YYYY-MM-DDTHH:MM'` (UTC) to its entry in `pipeline/send_followups.py`. The Windows task "Pye send due replies" runs `pipeline/run_due.py` (pythonw, no Claude) every 15 min and sends it in the lead's window. Check `--pending` and `build/due-runner.log`, and confirm the SENT/VERIFIED line afterwards.

**Why:** a Mr Gyro's reply was lost twice: a background sleep shell died when the app closed (25 Nov), and a Claude scheduled task hit the 5-hour usage limit (2 Dec). Ahmed: "next time nahi hona chaye ye".

**How to apply:** never use `sleep` loops or `create_scheduled_task` for lead sends. If a send is urgent and in window, send it right away. Related: [[send-only-on-explicit-yes]].
