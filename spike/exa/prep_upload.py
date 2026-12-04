"""Prep the Exa leads for Instantly. READ ONLY on HubSpot and Instantly; uploads nothing.
Out: build/exa_upload_H.csv, build/exa_upload_D.csv, build/exa_upload_review.csv"""
import csv, os, re, sys, time
from collections import Counter
PYE = r"C:\Users\muhammad.ahmed6\projects\gtm\pye"
sys.path.insert(0, os.path.join(PYE, "pipeline"))
import requests
import hubspot_age as HA
import instantly_api as IA


def post(url, **kw):
    for a in range(6):
        try:
            r = requests.post(url, **kw)
            if r.status_code == 429:
                time.sleep(3 + a * 3); continue
            return r
        except requests.RequestException:
            time.sleep(5 + a * 5)
    raise SystemExit("network failed: " + url)

rows = [r for r in csv.DictReader(open(os.path.join(PYE, "build", "exa_emails.csv"), encoding="utf-8"))
        if r["send_email"]]
emails = sorted({r["send_email"].lower() for r in rows})

# 1. live HubSpot by email
tok = HA.token()
hs = {}
for i in range(0, len(emails), 100):
    r = post("https://api.hubapi.com/crm/v3/objects/contacts/batch/read",
                      headers={"Authorization": "Bearer " + tok}, timeout=60,
                      json={"idProperty": "email", "properties": HA.PROPS,
                            "inputs": [{"id": e} for e in emails[i:i + 100]]})
    if r.status_code not in (200, 207):
        sys.exit("HubSpot failed: " + r.text[:150])
    for res in r.json().get("results", []):
        p = res["properties"]
        dates = [p[k][:10] for k in HA.TOUCH if p.get(k)]
        hs[(p.get("email") or "").lower()] = dict(email=(p.get("email") or "").lower(),
            lifecyclestage=p.get("lifecyclestage") or "", deals=p.get("num_associated_deals") or "0",
            last_touch=max(dates) if dates else "")
print("HubSpot contacts found:", len(hs))

# 1b. live HubSpot companies by domain (annotate only, house rule)
doms = sorted({e.split("@")[1] for e in emails if not re.search(r"gmail|yahoo|outlook|msn|hotmail|aol", e)})
hs_dom = {}
for d in doms:
    r = post("https://api.hubapi.com/crm/v3/objects/companies/search",
                      headers={"Authorization": "Bearer " + tok}, timeout=60,
                      json={"filterGroups": [{"filters": [{"propertyName": "domain", "operator": "EQ", "value": d}]}],
                            "properties": ["name", "domain", "lifecyclestage", "num_associated_deals"], "limit": 1})
    res = r.json().get("results", []) if r.status_code == 200 else []
    if res:
        p = res[0]["properties"]
        hs_dom[d] = f"{p.get('name')} ({p.get('lifecyclestage') or 'no stage'}, deals={p.get('num_associated_deals') or 0})"
    time.sleep(0.15)
print("HubSpot companies matched by domain:", len(hs_dom))

# 2. suppress
sup = {}
for r in csv.DictReader(open(os.path.join(PYE, "data", "suppress.csv"), encoding="utf-8-sig")):
    sup[(r.get("email") or "").strip().lower()] = r.get("reason", "")

# 3. Instantly: already a lead anywhere?
inst = {}
for e in emails:
    d = None
    for a in range(4):
        try:
            d = IA.api("POST", "/api/v2/leads/list", body={"search": e, "limit": 5}); break
        except Exception:
            time.sleep(5 + a * 5)
    try:
        if d is None: raise RuntimeError("no response")
        items = d.get("items", []) if isinstance(d, dict) else []
        if any((x.get("email") or "").lower() == e for x in items):
            inst[e] = "already in Instantly"
    except Exception as ex:
        inst[e] = "instantly check failed: " + str(ex)[:40]
    time.sleep(0.2)
print("Instantly hits:", len(inst))


def first_last(name):
    name = re.sub(r"\(.*?\)", "", name or "").split(",")[0].split(" and ")[0].strip()
    p = [x for x in name.split() if x.strip(".")]
    return (p[0], p[-1]) if len(p) >= 2 else ((p[0], "") if p else ("", ""))


ROLE_LOCALS = re.compile(r"^(info|contact|hello|events?|groupevents|catering|franchising|marketing|"
                         r"givingcommittee|orders|office|admin|team|careers|press|media)\b")
STATE_NAME = {"TX": "Texas", "FL": "Florida", "GA": "Georgia", "NC": "North Carolina", "OH": "Ohio", "MI": "Michigan",
              "MN": "Minnesota", "PA": "Pennsylvania", "VA": "Virginia", "CA": "California", "AZ": "Arizona",
              "TN": "Tennessee", "CO": "Colorado", "NJ": "New Jersey", "IL": "Illinois", "MA": "Massachusetts",
              "WA": "Washington", "OR": "Oregon", "LA": "Louisiana", "MD": "Maryland", "MO": "Missouri",
              "KS": "Kansas", "KY": "Kentucky", "OK": "Oklahoma", "HI": "Hawaii", "SC": "South Carolina",
              "IN": "Indiana", "NY": "New York", "UT": "Utah", "NV": "Nevada", "IA": "Iowa", "MS": "Mississippi"}
PROOF = "30 Burgers runs Pye in all seventeen of their restaurants."

H, D, review = [], [], []
for r in rows:
    e = r["send_email"].lower()
    why = []
    c = hs.get(e)
    if c:
        if not HA.quiet(e, {e: c}):
            why.append(f"in HubSpot ({c['lifecyclestage'] or 'no stage'}, deals={c['deals']}, last {c['last_touch'] or 'none'})")
    if e in sup:
        why.append("suppressed: " + sup[e])
    if e in inst:
        why.append(inst[e])
    if r["send_email_status"] == "catch_all":
        note = "catch_all"
    else:
        note = "ok"
    dom_note = hs_dom.get(e.split("@")[1], "")
    local = e.split("@")[0]
    role = bool(ROLE_LOCALS.match(local)) or r["send_email_is_role"] == "yes"
    fn, ln = first_last(r["dm_name"] or r["operator_names_in_news"])
    # only greet by name when the email is the named person's
    named = fn and not role and (fn.lower()[:3] in local or (ln and ln.lower()[:4] in local) or
                                 r["send_email_source"] == "guess (verified)")
    restaurant = re.sub(r"\s*\(.*?\)\s*", " ", r["business_name"]).strip()
    restaurant = re.sub(r",? (LLC|Inc\.?|LLC\.)$", "", restaurant).strip()
    city = r["city"].split("/")[0].strip()
    units = int(r["locations"]) if r["locations"].isdigit() else 0
    seq = "H" if units >= 3 and not r["franchise_brand"] else "D"
    out = {"Email": e, "First Name": fn if named else "", "Last Name": ln if named else "",
           "Company Name": restaurant, "State": r["state"], "Greet": fn if named else "there",
           "Restaurant": restaurant, "Proof": PROOF}
    if seq == "H":
        out["Where"] = f"across several locations, including {city}" if city else "across several locations"
    else:
        brand = r["franchise_brand"].split(";")[0].strip() or restaurant
        out["Restaurant"] = brand
        out["Company Name"] = restaurant
        out["NewLocation"] = f" in {city}" if city else (f" in {STATE_NAME.get(r['state'], r['state'])}")
        out["Article"] = "an" if brand[:1].lower() in "aeiou" else "a"
    meta = dict(id=r["id"], sequence=seq, email_status=note, email_source=r["send_email_source"],
                greeted_by_name="yes" if named else "no", dm_name=r["dm_name"], dm_title=r["dm_title"],
                hubspot_company=dom_note, signal=r["signal"], source_url=r["source_url"],
                blocked=" ; ".join(why))
    review.append({**out, **meta})
    if not why:
        (H if seq == "H" else D).append(out)

for name, data, cols in (("exa_upload_H.csv", H, ["Email", "First Name", "Last Name", "Company Name", "State", "Greet", "Restaurant", "Where", "Proof"]),
                         ("exa_upload_D.csv", D, ["Email", "First Name", "Last Name", "Company Name", "State", "Greet", "Restaurant", "Proof", "NewLocation", "Article"])):
    with open(os.path.join(PYE, "build", name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(data)
rc = list(dict.fromkeys(k for r in review for k in r))
with open(os.path.join(PYE, "build", "exa_upload_review.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rc); w.writeheader(); w.writerows(review)
print("rows", len(review), "blocked", sum(bool(r["blocked"]) for r in review), "H", len(H), "D", len(D))
print("blocked reasons", Counter(r["blocked"].split(" (")[0] for r in review if r["blocked"]))
print("named greet", sum(r["greeted_by_name"] == "yes" for r in review if not r["blocked"]),
      "catch_all", sum(r["email_status"] == "catch_all" for r in review if not r["blocked"]),
      "hubspot company match", sum(bool(r["hubspot_company"]) for r in review if not r["blocked"]))
