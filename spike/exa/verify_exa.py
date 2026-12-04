"""MillionVerifier for the Exa leads. Approved by Ahmed 2026-11-29 ("okay start").
Phase 1: every found address. Phase 2: guesses in order per domain, stopping at the
first ok, and skipping the rest of a domain once it shows catch_all.
Results -> build/exa_verified.csv (resumable: addresses already in it are skipped)."""
import csv, os, re, sys, collections, concurrent.futures as cf, requests
PYE = r"C:\Users\muhammad.ahmed6\projects\gtm\pye"
OUT = os.path.join(PYE, "build", "exa_verified.csv")
KEY = [l.split("=", 1)[1].strip() for l in open(os.path.join(PYE, ".env"), encoding="utf-8")
       if l.startswith("MILLIONVERIFIER_API_KEY=")][0]
CAP = 400

done = {}
if os.path.exists(OUT):
    for r in csv.DictReader(open(OUT, encoding="utf-8")):
        done[r["email"]] = r["result"]
fh = open(OUT, "a", newline="", encoding="utf-8")
w = csv.DictWriter(fh, fieldnames=["email", "kind", "result", "subresult", "role", "free"])
if not done:
    w.writeheader()
spent = 0


def check(e, kind):
    global spent
    if e in done:
        return done[e]
    if spent >= CAP:
        return "skipped_cap"
    spent += 1
    try:
        d = requests.get("https://api.millionverifier.com/api/v3/",
                         params={"api": KEY, "email": e, "timeout": 20}, timeout=40).json()
        row = dict(email=e, kind=kind, result=d.get("result", "error"),
                   subresult=d.get("subresult", ""), role=d.get("role", ""), free=d.get("free", ""))
    except Exception as ex:
        row = dict(email=e, kind=kind, result="error", subresult=str(ex)[:60])
    w.writerow(row); fh.flush()
    done[e] = row["result"]
    return row["result"]


rows = list(csv.DictReader(open(os.path.join(PYE, "build", "exa_emails.csv"), encoding="utf-8")))
EM = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
found = sorted({e for r in rows for e in EM.findall(r["all_emails"].lower())})
with cf.ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda e: check(e, "found"), found))
catch_doms = {e.split("@")[1] for e in found if done.get(e) == "catch_all"}
print("phase1", collections.Counter(done[e] for e in found), "catch-all domains", len(catch_doms))


def per_lead(r):
    gs = EM.findall(r["pattern_guesses_UNVERIFIED"].lower())
    for g in gs:
        dom = g.split("@")[1]
        if dom in catch_doms:
            return
        res = check(g, "guess")
        if res == "catch_all":
            catch_doms.add(dom); return
        if res == "ok":
            return


with cf.ThreadPoolExecutor(6) as ex:
    list(ex.map(per_lead, rows))
fh.close()
print("credits used this run", spent)
print("all", collections.Counter(done.values()))
