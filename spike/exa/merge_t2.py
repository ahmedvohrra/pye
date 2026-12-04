"""Merge Exa test 2 signal files -> build/exa_test2.csv. Free, read-only on sources."""
import csv, os, re, glob
from collections import Counter, defaultdict
D = os.path.dirname(os.path.abspath(__file__))
PYE = r"C:\Users\muhammad.ahmed6\projects\gtm\pye"
NOTES = r"C:\Users\muhammad.ahmed6\AppData\Roaming\Claude\side-session-notes\local_6c642451-78c6-420d-ba74-a2e3f98bb9a9"
STOP = {"the", "restaurant", "restaurants", "group", "llc", "inc", "ltd", "limited", "co", "company", "corp",
        "hospitality", "and", "cafe", "grill", "kitchen", "franchisee", "concepts", "holdings", "bar", "uk"}
POS = ("skytab", "shift4", "harbortouch", "positouch", "restaurant manager", "future pos", "focus pos", "spoton")


def norm(s):
    s = re.sub(r"\(.*?\)", " ", (s or "").lower().replace("&amp;", "&"))
    return " ".join(t for t in re.findall(r"[a-z0-9]+", s) if t not in STOP)


def dom(s):
    s = re.sub(r"^https?://", "", (s or "").strip().lower()).split("/")[0]
    return s[4:] if s.startswith("www.") else s


def num(s):
    m = re.search(r"\d+", (s or "").replace(",", ""))
    return int(m.group()) if m else None


SPECS = {  # file: (n cols, mapping index -> field)
    "t2_hiring_exec.txt": ["signal", "name", "person", "title", "city", "state", "locations", "website", "evidence", "url", "date", "q"],
    "t2_hotel_dunkin.txt": ["signal", "name", "person", "title", "city", "state", "locations", "website", "pos", "evidence", "url", "date", "q"],
    "t2_uk_ca.txt": ["country", "name", "person", "brand", "city", "state", "locations", "website", "evidence", "url", "date", "q"],
    "t2_funding_permit_pos.txt": ["signal", "name", "person", "title", "city", "state", "locations", "website", "pos", "evidence", "url", "date", "q"],
}
rows, bad = [], Counter()
for fn, cols in SPECS.items():
    p = os.path.join(D, fn)
    if not os.path.exists(p):
        print("missing", fn); continue
    for line in open(p, encoding="utf-8"):
        f = [x.strip().replace("&amp;", "&") for x in line.strip().split("|")]
        if len(f) < len(cols) - 1 or not f[1]:
            if line.strip(): bad[fn] += 1
            continue
        if len(f) > len(cols):  # extra pipes inside evidence
            k = cols.index("evidence"); extra = len(f) - len(cols)
            f = f[:k] + [" | ".join(f[k:k + extra + 1])] + f[k + extra + 1:]
        r = dict(zip(cols, f + [""] * (len(cols) - len(f))))
        if fn == "t2_uk_ca.txt":
            r["signal"] = "uk_opening" if r["country"] == "UK" else "canada_opening"
        r.setdefault("pos", ""); r.setdefault("title", ""); r.setdefault("brand", "")
        r["country"] = r.get("country") or "US"
        r["website"] = dom(r["website"])
        rows.append(r)
print("bad lines", dict(bad))

# known: master, first exa test, UK/CA lists in notes
known_dom, known_name = {}, {}
for r in csv.DictReader(open(os.path.join(PYE, "master.csv"), encoding="utf-8-sig")):
    d = dom(r.get("domain") or r.get("website"))
    if d: known_dom.setdefault(d, "master")
    for k in ("restaurant", "legal_entity"):
        n = norm(r.get(k))
        if len(n) >= 5: known_name.setdefault(n, "master")
for r in csv.DictReader(open(os.path.join(PYE, "build", "exa_test.csv"), encoding="utf-8")):
    if r["website"]: known_dom.setdefault(r["website"], "exa test 1")
    n = norm(r["business_name"])
    if len(n) >= 5: known_name.setdefault(n, "exa test 1")
for p in glob.glob(os.path.join(NOTES, "uk*.csv")) + glob.glob(os.path.join(NOTES, "*canada*.csv")):
    try:
        for r in csv.DictReader(open(p, encoding="utf-8-sig")):
            for k, v in r.items():
                kl = (k or "").lower()
                if not v: continue
                if kl in ("domain", "website", "site"):
                    known_dom.setdefault(dom(v), os.path.basename(p))
                elif kl in ("company", "company_name", "restaurant", "business", "name", "company name"):
                    n = norm(v)
                    if len(n) >= 5: known_name.setdefault(n, os.path.basename(p))
    except Exception:
        pass

seen, out = set(), []
for r in rows:
    key = (r["signal"], r["website"] or norm(r["name"]))
    if key in seen: continue
    seen.add(key)
    n = norm(r["name"])
    r["known_from"] = known_dom.get(r["website"]) if r["website"] else None
    r["known_from"] = r["known_from"] or (known_name.get(n) if len(n) >= 5 else None) or ""
    units = num(r["locations"])
    pos = (r["pos"] + " " + r["evidence"]).lower()
    fresh = (r["date"] or "") >= "2026-09-01"
    sig = r["signal"]
    if sig == "hotel_pantry":
        fit = "hotel vertical (Jègil 2 Dec)" + ("; Shift4-family POS stated" if any(b in pos for b in POS) else "")
        icp = "pass" if (units and units >= 3) or any(b in pos for b in POS) else "unclear"
    elif units and units >= 3 and units < 50:
        icp, fit = "pass", f"{units} units"
    elif units and units >= 50:
        icp, fit = "pass", f"{units} units, large"
    elif any(b in pos for b in POS):
        icp, fit = "pass", "Shift4/SpotOn family"
    elif r["brand"] or sig in ("dunkin_host", "funding"):
        icp, fit = "pass", "franchisee/operator opening or buying"
    else:
        icp, fit = "unclear", "size not stated"
    r["icp"], r["fit"] = icp, fit
    r["fresh_since_sep"] = "yes" if fresh else ("no date" if not r["date"] else "no")
    out.append(r)

cols = ["signal", "country", "name", "person", "title", "brand", "city", "state", "locations", "website", "pos",
        "evidence", "url", "date", "fresh_since_sep", "known_from", "icp", "fit", "q"]
with open(os.path.join(PYE, "build", "exa_test2.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(out)

print(f"{'signal':16}{'rows':>6}{'new':>6}{'new+pass':>10}{'fresh':>7}{'person':>8}{'site':>6}")
by = defaultdict(list)
for r in out: by[r["signal"]].append(r)
for s, L in sorted(by.items()):
    new = [r for r in L if not r["known_from"]]
    good = [r for r in new if r["icp"] == "pass"]
    print(f"{s:16}{len(L):6}{len(new):6}{len(good):10}{sum(r['fresh_since_sep']=='yes' for r in good):7}"
          f"{sum(bool(r['person']) for r in good):8}{sum(bool(r['website']) for r in good):6}")
print("total", len(out), "new+pass", sum(1 for r in out if not r["known_from"] and r["icp"] == "pass"))
print("known_from", Counter(r["known_from"] for r in out if r["known_from"]))
