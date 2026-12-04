"""Upload the 73 Exa leads (Ahmed approved 2026-11-30: "73 exa leads approved"), then read back.
Usage: python upload_exa.py [--apply]"""
import csv, os, sys, time, json
PYE = r"C:\Users\muhammad.ahmed6\projects\gtm\pye"
sys.path.insert(0, os.path.join(PYE, "pipeline"))
import upload_missing as UM
from instantly_api import paged

SKIP = UM.SKIP
FILES = ["H-multi-location_named", "H-multi-location_no-name", "D-opening_named", "D-opening_no-name"]
apply = "--apply" in sys.argv
camps = {c["name"]: c for c in paged("/api/v2/campaigns")}
log = open(os.path.join(PYE, "build", "exa_upload.log"), "a", encoding="utf-8")
summary = {}
for short in FILES:
    name = "Pye " + short.replace("_", " ")
    if name not in camps:
        sys.exit("no campaign " + name)
    cid = camps[name]["id"]
    rows = list(csv.DictReader(open(os.path.join(PYE, "build", f"exa_upload_{short}.csv"), encoding="utf-8")))
    there = UM.held(cid)
    add = [r for r in rows if r["Email"].lower() not in there]
    print(f"{name}: file {len(rows)}, already there {len(rows) - len(add)}, to add {len(add)}, status {camps[name].get('status')}")
    ok = fail = 0
    if apply:
        for r in add:
            cv = {k: v for k, v in r.items() if k not in SKIP and v}
            body = {"campaign": cid, "email": r["Email"], "company_name": r.get("Company Name") or "",
                    "custom_variables": cv}
            if r.get("First Name"): body["first_name"] = r["First Name"]
            if r.get("Last Name"): body["last_name"] = r["Last Name"]
            res = UM.call("POST", "/api/v2/leads", body)
            if isinstance(res, dict) and res.get("id"):
                ok += 1
                log.write(f"{time.strftime('%Y-%m-%d %H:%M')}\t{name}\t{r['Email']}\t{res['id']}\n")
            else:
                fail += 1; print("   no id:", r["Email"], str(res)[:120])
            time.sleep(0.25)
    summary[name] = dict(cid=cid, rows=rows, ok=ok, fail=fail)
log.close()

if not apply:
    sys.exit(0)
time.sleep(5)
# read back: every lead in the campaign, then check our rows + variables
print("\nREAD BACK")
for name, s in summary.items():
    want = {r["Email"].lower(): r for r in s["rows"]}
    got, start = {}, None
    while True:
        body = {"campaign": s["cid"], "limit": 100}
        if start: body["starting_after"] = start
        rr = UM.call("POST", "/api/v2/leads/list", body)
        for it in rr.get("items") or []:
            e = (it.get("email") or "").lower()
            if e in want: got[e] = it
        start = rr.get("next_starting_after")
        if not start or not rr.get("items"): break
    bad = []
    for e, r in want.items():
        it = got.get(e)
        if not it:
            bad.append((e, "missing")); continue
        p = it.get("payload") or {}
        for k, v in r.items():
            if k in SKIP or not v: continue
            if str(p.get(k, "")).strip() != v.strip():
                bad.append((e, f"{k}: want {v!r} got {p.get(k)!r}"))
    print(f"{name}: posted ok {s['ok']} fail {s['fail']} | in campaign {len(got)}/{len(want)} | variable mismatches {len(bad)}")
    for b in bad[:10]: print("   ", b)
