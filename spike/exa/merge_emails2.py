"""Join Exa site/owner finds with a free site scrape -> build/exa_emails.csv.
No paid calls: restaurant_email.emails_on_site only fetches the business's own pages.
No verification. No phone numbers are read or written."""
import csv, os, re, sys, concurrent.futures as cf
D = os.path.dirname(os.path.abspath(__file__))
PYE = r"C:\Users\muhammad.ahmed6\projects\gtm\pye"
sys.path.insert(0, os.path.join(PYE, "pipeline"))
os.environ.pop("SERPER_API_KEY", None)
import restaurant_email as RE

leads = {r["id"]: r for r in csv.DictReader(open(os.path.join(D, "us2.csv"), encoding="utf-8"))}
found = {}
for k in range(1, 5):
    p = os.path.join(D, f"out2_{k}.txt")
    if not os.path.exists(p):
        print("missing", p); continue
    for line in open(p, encoding="utf-8"):
        f = [x.strip() for x in line.strip().split("|")]
        if len(f) < 9 or not re.match(r"U\d{3}", f[0]):
            continue
        f = f[:8] + [" | ".join(f[8:])]
        found[f[0]] = dict(zip(["id", "site", "exa_emails", "exa_email_src", "dm_name", "dm_title",
                                "dm_linkedin", "confidence", "notes"], f))

PHONE = re.compile(r"\+?1?[\s.(-]*\d{3}[\s.)-]*\d{3}[\s.-]*\d{4}")


def clean_dom(s):
    s = (s or "").lower().strip()
    s = re.sub(r"^https?://", "", s).split("/")[0]
    return s[4:] if s.startswith("www.") else s


def scrape(i):
    site = clean_dom(found.get(i, {}).get("site") or leads[i]["website"])
    if not site or "." not in site:
        return i, site, {}
    try:
        return i, site, dict(RE.emails_on_site(site))
    except Exception as e:
        return i, site, {}


ids = list(leads)
with cf.ThreadPoolExecutor(8) as ex:
    scraped = {i: (s, f) for i, s, f in ex.map(scrape, ids)}

out = []
for i in ids:
    L, X = leads[i], found.get(i, {})
    site, sf = scraped[i]
    exa_em = [e.strip().lower() for e in re.split(r"[,;\s]+", X.get("exa_emails", "")) if "@" in e]
    all_em = dict(sf)
    for e in exa_em:
        all_em.setdefault(e, "from exa")
    owner = [e for e, g in all_em.items() if g == "owner_direct"]
    role = [e for e, g in all_em.items() if g in ("business", "from exa")]
    free = [e for e, g in all_em.items() if g == "freemail"]
    dm = X.get("dm_name", "") or L.get("person", "").split(";")[0].split(",")[0].strip()
    # does any personal mailbox look like the decision maker?
    dm_email = ""
    if dm and owner:
        parts = [p.lower() for p in re.findall(r"[A-Za-z]+", dm) if len(p) > 1]
        for e in owner:
            loc = e.split("@")[0]
            if parts and (parts[0] in loc or (len(parts) > 1 and parts[-1] in loc)):
                dm_email = e; break
    best = dm_email or (owner[0] if owner else (free[0] if free else (role[0] if role else "")))
    kind = ("decision maker" if dm_email else "personal on domain" if owner else
            "freemail (often owner)" if free else "role inbox" if role else "none")
    row = dict(id=i, signal=L["signal"], business_name=L["name"], franchise_brand=L["brand"],
               city=L["city"], state=L["state"], locations=L["locations"], evidence=L["evidence"],
               source_url=L["url"], published=L["date"], fit=L["fit"], website=site,
               dm_name=dm, dm_title=X.get("dm_title", "") or L.get("title", ""), dm_linkedin=X.get("dm_linkedin", ""),
               operator_names_in_news=L["person"],
               best_email=best, best_email_kind=kind,
               all_emails="; ".join(f"{e} [{g}]" for e, g in all_em.items()),
               exa_confidence=X.get("confidence", ""), exa_notes=X.get("notes", ""),
               verified="no (not verified, by design)")
    for k, v in row.items():
        if isinstance(v, str) and PHONE.search(v) and k not in ("source_url", "dm_linkedin"):
            row[k] = PHONE.sub("[phone removed]", v)
    out.append(row)

dst = os.path.join(PYE, "build", "exa_emails2.csv")
with open(dst, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

from collections import Counter
print("leads", len(out), "exa rows", len(found))
print("with website", sum(bool(r["website"]) for r in out))
print("with dm name", sum(bool(r["dm_name"]) for r in out))
by = {}
for r in out: by.setdefault(r["signal"], Counter())[r["best_email_kind"]] += 1
for k, v in sorted(by.items()): print(" ", k, dict(v))
print("email kinds", Counter(r["best_email_kind"] for r in out))
