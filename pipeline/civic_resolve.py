"""Resolve a franchisee / restaurant LLC to the human who owns it, using free
open government data. No API key, no CAPTCHA, no scraping.

Why this exists: the Secretary-of-State sites that would answer this nationally
(California, Massachusetts) sit behind Incapsula and cannot be automated. But
several cities publish the same fact -- who owns this licensed business -- as an
open dataset, because business licensing is municipal, not state.

Coverage is city-level, not national. A miss means "not in a covered
jurisdiction", not "no such owner". Run --coverage to see the list.

  python civic_resolve.py --entity "CHICAGOLAND COMMISSARY"
  python civic_resolve.py --csv in.csv --col franchisee_entity -o out.csv
"""
import argparse
import csv
import re
import sys
import time

import requests

UA = {'User-Agent': 'Mozilla/5.0 (compatible; pye-gtm-research/1.0)'}
TIMEOUT = 60
Q = "'"


def _get(url, params):
    r = requests.get(url, params=params, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def _esc(s):
    return s.replace(Q, Q + Q)


def _like(col, val):
    return 'upper(' + col + ') like ' + Q + '%' + _esc(val.upper()) + '%' + Q


# ------------------------------------------------------------------ Chicago
def chicago(entity):
    """Chicago business licences -> Business Owners table (first, last, title)."""
    base = 'https://data.cityofchicago.org/resource'
    lic = _get(base + '/r5kz-chrr.json', {
        '$select': ('account_number,legal_name,doing_business_as_name,'
                    'license_description,address,city,state,zip_code'),
        '$where': _like('legal_name', entity) + ' or ' + _like('doing_business_as_name', entity),
        '$limit': 200})
    if not lic:
        return []
    accts = sorted({l['account_number'] for l in lic if l.get('account_number')})
    inlist = ','.join(Q + a + Q for a in accts[:200])
    owners = _get(base + '/ezma-pppn.json',
                  {'$where': 'account_number in(' + inlist + ')', '$limit': 1000})
    bya = {}
    for l in lic:
        bya.setdefault(l['account_number'], l)
    out = []
    for o in owners:
        if not (o.get('owner_first_name') and o.get('owner_last_name')):
            continue
        l = bya.get(o['account_number'], {})
        out.append({'source': 'chicago',
                    'first_name': o['owner_first_name'].title(),
                    'last_name': o['owner_last_name'].title(),
                    'title': o.get('owner_title', ''),
                    'entity': l.get('legal_name', ''),
                    'dba': l.get('doing_business_as_name', ''),
                    'address': l.get('address', ''),
                    'city': 'Chicago', 'state': 'IL'})
    return out


# -------------------------------------------------- generic Socrata sources
SOCRATA = [
    {'name': 'new_orleans', 'dom': 'data.nola.gov', 'ds': 'iqay-p646',
     'ent': ['ownername'], 'owner': 'ownername',
     'extra': ['businessaddress', 'businessphone', 'businesstype'],
     'city': 'New Orleans', 'state': 'LA'},
    {'name': 'montgomery_md', 'dom': 'data.montgomerycountymd.gov', 'ds': 'dkrp-gr48',
     'ent': ['owner', 'business_name'], 'owner': 'owner',
     'extra': ['business_name', 'address', 'city', 'zip'],
     'city': 'Montgomery County', 'state': 'MD'},
    {'name': 'princegeorges_md', 'dom': 'data.princegeorgescountymd.gov', 'ds': 'umjn-t2iz',
     'ent': ['owner'], 'owner': 'owner', 'extra': [],
     'city': "Prince George's County", 'state': 'MD'},
    {'name': 'texas_tabc', 'dom': 'data.texas.gov', 'ds': '7hf9-qc9f',
     'ent': ['owner', 'trade_name'], 'owner': 'owner',
     'extra': ['trade_name', 'address', 'city', 'zip'],
     'city': '', 'state': 'TX'},
    {'name': 'cambridge_ma', 'dom': 'data.cambridgema.gov', 'ds': 'iect-ma2e',
     'ent': ['applicant_name'], 'owner': 'applicant_name', 'extra': [],
     'city': 'Cambridge', 'state': 'MA'},
]

SUFFIX_RE = re.compile(r',?\s*(LLC|L\.L\.C\.?|INC\.?|CORP\.?|CORPORATION|LTD\.?|LP|CO\.?)\s*$', re.I)
ENT_SUFFIX = re.compile(
    r'\b(LLC|L\.L\.C|INC|CORP|LTD|LP|CO|COMPANY|ENTERPRISES|HOLDINGS|GROUP|TRUST)\b\.?',
    re.I)


def looks_human(v):
    v = (v or '').strip()
    if not v or ENT_SUFFIX.search(v):
        return False
    if not re.fullmatch(r"[A-Za-z][A-Za-z.'\- ]{3,44}", v):
        return False
    return 1 <= v.count(' ') <= 3


def socrata_lookup(cfg, entity):
    where = ' or '.join(_like(c, entity) for c in cfg['ent'])
    sel = ','.join([cfg['owner']] + cfg['extra'])
    try:
        rows = _get('https://' + cfg['dom'] + '/resource/' + cfg['ds'] + '.json',
                    {'$select': sel, '$where': where, '$limit': 60})
    except Exception:
        return []
    out = []
    for r in rows:
        v = r.get(cfg['owner'], '')
        # some jurisdictions write "PERSON NAME / ENTITY, INC."
        for part in re.split(r'\s*/\s*', v):
            if looks_human(part):
                bits = part.split()
                out.append({'source': cfg['name'],
                            'first_name': bits[0].title(),
                            'last_name': bits[-1].title(),
                            'title': '',
                            'entity': v,
                            'dba': r.get('trade_name') or r.get('business_name', ''),
                            'address': r.get('address') or r.get('businessaddress', ''),
                            'city': cfg['city'], 'state': cfg['state']})
                break
    return out


# A LIKE '%stem%' search on a generic stem matches half the city. "DONUTS, LLC"
# stems to "DONUTS" and returned 136 unrelated people; "CORPORATION" returned 353.
# Anything not distinctive enough to identify one business must not be searched.
GENERIC = {'donuts', 'donut', 'coffee', 'foods', 'food', 'management', 'holdings',
           'corporation', 'corp', 'company', 'group', 'enterprises', 'ventures',
           'restaurants', 'restaurant', 'services', 'service', 'brands', 'retail',
           'investments', 'partners', 'associates', 'hospitality', 'llc', 'inc'}
MAX_PEOPLE_PER_ENTITY = 8


def distinctive(entity):
    """True if the stem is specific enough that a substring match means something."""
    stem = SUFFIX_RE.sub('', entity or '').strip(' ,.')
    toks = [t for t in re.findall(r"[A-Za-z&']+", stem.lower()) if len(t) > 1]
    meaningful = [t for t in toks if t not in GENERIC]
    if not meaningful:
        return False
    # need either two meaningful words, or one reasonably long distinctive one
    return len(meaningful) >= 2 or len(meaningful[0]) >= 8


def resolve(entity):
    if not distinctive(entity):
        return []
    hits = []
    try:
        hits += chicago(entity)
    except Exception:
        pass
    for cfg in SOCRATA:
        hits += socrata_lookup(cfg, entity)
    seen, out = set(), []
    for h in hits:
        k = (h['first_name'].lower(), h['last_name'].lower(), h['source'])
        if k in seen:
            continue
        seen.add(k)
        out.append(h)
    # a real small operator has a handful of officers, not dozens. A flood means
    # the name matched many businesses, so the match is worthless.
    if len(out) > MAX_PEOPLE_PER_ENTITY:
        return []
    return out


def coverage():
    return ['Chicago IL      - full owner table, first + last + title, 100% on licensed food',
            'New Orleans LA  - occupational licences, owner name + phone + business type',
            'Montgomery County MD - food inspections, owner field',
            "Prince George's County MD - food inspections, owner field",
            'Texas           - TABC alcohol licences only (so: bars and restaurants that serve)',
            'Cambridge MA    - food establishment permits']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--entity')
    ap.add_argument('--csv')
    ap.add_argument('--col', default='franchisee_entity')
    ap.add_argument('-o', '--out', default='civic_resolved.csv')
    ap.add_argument('--coverage', action='store_true')
    a = ap.parse_args()

    if a.coverage:
        print('jurisdictions covered:')
        for c in coverage():
            print('  - ' + c)
        return

    if a.entity:
        hits = resolve(a.entity)
        if not hits:
            print('no match in covered jurisdictions')
        for h in hits:
            print('  {} {:20s} {:16s} {:16s} {}'.format(
                h['first_name'], h['last_name'], h['title'][:16], h['source'], h['entity'][:40]))
        return

    if not a.csv:
        sys.exit('need --entity or --csv')

    rows = list(csv.DictReader(open(a.csv, encoding='utf-8-sig')))
    if not rows:
        sys.exit('empty input')
    owner_fields = ['owner_' + k for k in
                    ('source', 'first_name', 'last_name', 'title',
                     'entity', 'dba', 'address', 'city', 'state')]
    fieldnames = list(rows[0].keys()) + owner_fields
    got = 0
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        w.writeheader()
        for i, r in enumerate(rows, 1):
            raw = (r.get(a.col) or '').strip()
            ent = re.sub(r',?\s*(LLC|L\.L\.C\.?|INC\.?|CORP\.?|LTD\.?)\s*$', '', raw, flags=re.I)
            hits = resolve(ent) if len(ent) > 3 else []
            if hits:
                got += 1
            for h in (hits or [{}]):
                rec = dict(r)
                rec.update({'owner_' + k: v for k, v in h.items()})
                w.writerow(rec)
            if i % 20 == 0:
                print('  {}/{}  resolved so far: {}'.format(i, len(rows), got), flush=True)
            time.sleep(0.3)
    print('\nresolved {}/{} = {:.0%} -> {}'.format(got, len(rows), got / max(1, len(rows)), a.out))
    print('note: coverage is city-level. A miss means "not in a covered jurisdiction",')
    print('      not "no such owner". Run --coverage to see the list.')


if __name__ == '__main__':
    main()
