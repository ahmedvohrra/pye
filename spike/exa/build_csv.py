"""Build build/exa_test.csv from the Exa test row files. Read-only on master.csv."""
import csv, re, sys, os
from urllib.parse import urlparse

D = os.path.dirname(os.path.abspath(__file__))
PYE = r"C:\Users\muhammad.ahmed6\projects\gtm\pye"

SHIFT4_SPOTON = ("skytab", "shift4", "harbortouch", "positouch", "restaurant manager",
                 "future pos", "focus pos", "spoton")
STOP = {"the", "restaurant", "restaurants", "group", "llc", "inc", "co", "company", "corp",
        "corporation", "hospitality", "and", "cafe", "grill", "kitchen", "franchisee",
        "franchisees", "concepts", "holdings", "pizza", "bar"}


def norm(s):
    s = (s or "").lower().replace("&amp;", "&")
    s = re.sub(r"\(.*?\)", " ", s)
    toks = [t for t in re.findall(r"[a-z0-9]+", s) if t not in STOP]
    return " ".join(toks)


def dom(s):
    s = (s or "").strip().lower()
    if not s:
        return ""
    if "://" in s:
        s = urlparse(s).netloc
    s = s.split("/")[0]
    return s[4:] if s.startswith("www.") else s


def rows(fn, kind):
    out = []
    path = os.path.join(D, fn)
    if not os.path.exists(path):
        print("missing", fn); return out
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("SEARCHES_USED"):
            continue
        p = [x.strip().replace("&amp;", "&") for x in line.split("|")]
        if kind == "news":            # 11 cols
            if len(p) != 11: print("bad", fn, len(p), line[:60]); continue
            name, ops, brand, city, st, n, web, sig, url, date, q = p; pos = ""
        elif kind == "news_pos":      # 12 cols
            if len(p) != 12: print("bad", fn, len(p), line[:60]); continue
            name, ops, brand, city, st, n, web, pos, sig, url, date, q = p
        else:                          # company, 9 cols
            if len(p) != 9: print("bad", fn, len(p), line[:60]); continue
            name, city, st, n, web, emp, desc, url, q = p
            ops = brand = pos = date = ""
            sig = desc + (f"; ~{emp} employees" if emp else "")
            if not web and "linkedin" not in url:
                web = dom(url)
        m = re.match(r"\d+", n.replace(",", ""))
        out.append(dict(source_search=q, search_type="company" if kind == "company" else "news",
                        business_name=name, operator_names=ops, franchise_brand=brand,
                        city=city, state=st, locations=int(m.group()) if m else "",
                        website=dom(web), pos_stated=pos, signal=sig, source_url=url,
                        published=date))
    return out


all_rows = rows("news_me.txt", "news") + rows("news_a.txt", "news") + \
    rows("news_b.txt", "news_pos") + rows("company.txt", "company")

# master lookups
mdom, mname = {}, {}
with open(os.path.join(PYE, "master.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        d = dom(r.get("domain") or r.get("website"))
        if d: mdom.setdefault(d, r)
        for k in ("restaurant", "legal_entity"):
            n = norm(r.get(k))
            if len(n) >= 5: mname.setdefault(n, r)

US = {"AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN","IA","KS","KY","LA",
      "ME","MD","MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ","NM","NY","NC","ND","OH","OK",
      "OR","PA","RI","SC","SD","TN","TX","UT","VT","VA","WA","WV","WI","WY","DC"}

seen, out = {}, []
for r in all_rows:
    key = r["website"] or norm(r["business_name"]) + "|" + norm(r["operator_names"])
    key2 = norm(r["business_name"]) + "|" + r["city"].lower()
    if key in seen or key2 in seen:
        (seen.get(key) or seen[key2])["source_search"] += ";" + r["source_search"]; continue
    seen[key] = seen[key2] = r
    # master match
    hit, how = None, ""
    if r["website"] and r["website"] in mdom:
        hit, how = mdom[r["website"]], "domain"
    else:
        n = norm(r["business_name"])
        if len(n) >= 5 and n in mname:
            hit, how = mname[n], "name"
    r["in_master"] = f"yes ({how})" if hit else "no"
    r["master_email_domain"] = (hit.get("email", "").split("@")[-1] if hit else "")
    r["master_sequence"] = hit.get("sequence", "") if hit else ""
    # ICP
    units = r["locations"] if isinstance(r["locations"], int) else None
    pos = r["pos_stated"].lower()
    sig = r["signal"].lower()
    fresh = r["published"] >= "2026-10-29" if r["published"] else False
    opening = any(w in sig for w in ("open", "deal", "signed", "lease", "coming", "planned",
                                     "plans", "develop", "permit", "construction", "launch"))
    us = r["state"][:2].upper() in US
    if not us:
        icp, why = "fail", "not US / no state"
    elif units and units >= 3:
        icp, why = "pass", f"{units} units"
    elif r["franchise_brand"] and opening:
        icp, why = "pass", "franchisee opening a store"
    elif pos and any(b in pos for b in SHIFT4_SPOTON):
        icp, why = "pass", f"single/unknown size on {r['pos_stated']}"
    elif units and units < 3:
        icp, why = "fail", f"{units} units, no Shift4/SpotOn"
    else:
        icp, why = "unclear", "unit count not stated"
    if units and units >= 50:
        why += "; large chain (enterprise, not SMB)"
    if not r["published"] and r["search_type"] == "news":
        why += "; undated source"
    if r["published"] and not fresh:
        why += f"; stale source ({r['published']})"
    r["icp_verdict"], r["icp_reason"] = icp, why
    out.append(r)

cols = ["business_name", "operator_names", "franchise_brand", "city", "state", "locations",
        "website", "pos_stated", "signal", "source_url", "published", "search_type",
        "source_search", "in_master", "master_email_domain", "master_sequence",
        "icp_verdict", "icp_reason"]
dst = os.path.join(PYE, "build", "exa_test.csv")
with open(dst, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(out)

from collections import Counter
print("raw rows", len(all_rows), "unique", len(out))
print("by type", Counter(r["search_type"] for r in out))
print("in master", Counter(r["in_master"] for r in out))
print("icp", Counter(r["icp_verdict"] for r in out))
print("new+pass", sum(1 for r in out if r["in_master"] == "no" and r["icp_verdict"] == "pass"))
print("new+pass by type", Counter(r["search_type"] for r in out if r["in_master"] == "no" and r["icp_verdict"] == "pass"))
for r in out:
    if r["in_master"] != "no":
        print("  MASTER:", r["business_name"], r["website"], r["in_master"], r["master_sequence"])
