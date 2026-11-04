"""Build an enrichment-ready independent-restaurant list for one metro.

This is the motion that actually works, and the measurements say why.

    civic licence data  ->  owner first name, last name, TITLE   (Chicago: 100%)
    OpenStreetMap       ->  the restaurant's REAL website domain (63% of venues)
    join on venue name  ->  owner + domain in one row
    then either
      restaurant_email.py   free, 28% measured
      FullEnrich w/ domain  ~$0.058, 60% measured, mostly DELIVERABLE

The franchise motion fails at exactly the step this one passes: a franchisee's
company is a shell LLC with no domain, so an enricher resolves the FRANCHISOR's
domain and hands back corporate addresses. An independent owns its domain, so
the same provider works.

  python independents.py --city Chicago -o ../data/chicago_independents.csv
  python independents.py --city Chicago --min-units 4 --max-units 20   # ICP band
"""
import argparse
import collections
import csv
import json
import re
import time
from urllib.parse import urlparse

import requests

import provenance

UA = {'User-Agent': 'pye-gtm-research/1.0'}
OVERPASS = ['https://overpass-api.de/api/interpreter',
            'https://overpass.kumi.systems/api/interpreter']

# Civic sources that expose the human owner behind a licensed food business.
#
# Two shapes:
#   'owners'    a separate owner table joined on account_number (Chicago only,
#               and the best of them: split first/last plus a title)
#   'owner_col' the owner name sits on the licence row itself
#
# Verified 2026-09-07 by sampling each dataset and measuring how often the owner
# field holds a human name rather than an entity.
CIVIC = {
    'Chicago': {
        'domain': 'data.cityofchicago.org', 'licences': 'r5kz-chrr',
        'owners': 'ezma-pppn',
        'where': "license_description like '%Retail Food%' and expiration_date > '{today}'",
        'dba_col': 'doing_business_as_name', 'human_rate': 1.00,
    },
    'San Francisco': {
        'domain': 'data.sfgov.org', 'licences': 'g8m3-pdis',
        'owner_col': 'ownership_name', 'dba_col': 'dba_name',
        'where': 'location_end_date is null',
        'select': 'ownership_name,dba_name,full_business_address,business_zip',
        'human_rate': 0.68,
    },
    'New Orleans': {
        'domain': 'data.nola.gov', 'licences': 'iqay-p646',
        'owner_col': 'ownername', 'dba_col': 'ownername',
        'select': 'ownername,businessaddress,businessphone,businesstype,city',
        'human_rate': 0.38,
    },
}

# Metros with no published owner data. OpenStreetMap still gives the venue and
# its real website, so these run business-level: no owner name, but a real
# restaurant and a real inbox. New York alone has 13,271 venues with a website,
# which is more than every owner-data metro combined.
OSM_ONLY_OK = True

NOISE = re.compile(r'\b(the|restaurant|cafe|caf|coffee|bar|grill|kitchen|inc|llc|co|'
                   r'company|ltd|corp|chicago)\b')

# National chains and contract caterers are not the ICP. They slip in because a
# franchisee's licence carries the brand as its DBA, and the OSM website tag then
# points at the brand's corporate site (locations.tacobell.com), which is exactly
# the wrong-domain failure this pipeline exists to avoid.
CHAINS = re.compile(
    r'\b(SUBWAY|MCDONALD|DUNKIN|STARBUCKS|BURGER KING|WENDY|KFC|TACO BELL|PIZZA HUT|'
    r'DOMINO|POPEYE|CHIPOTLE|PANERA|JIMMY JOHN|POTBELLY|JERSEY MIKE|7.ELEVEN|CIRCLE K|'
    r'DAIRY QUEEN|SONIC|ARBY|HARDEE|CHICK.FIL.A|PANDA EXPRESS|WINGSTOP|LITTLE CAESAR|'
    r'PAPA JOHN|FIVE GUYS|SMOOTHIE KING|BASKIN|AUNTIE ANNE|CINNABON|QUIZNOS|BLIMPIE|'
    r'WHITE CASTLE|PORTILLO|CULVER|SWEETGREEN|CHIPOTLE|SHAKE SHACK|RAISING CANE|'
    r'JAMBA|FRESHII|CAVA|NOODLES & CO|QDOBA|MOE.S SOUTHWEST|CHECKERS|CHURCH.S|'
    r'ARAMARK|SODEXO|COMPASS GROUP|LEVY (PREMIUM|RESTAURANTS)|SSP AMERICA|HMSHOST|'
    r'DELAWARE NORTH|FLIK |HUDSON GROUP|WHOLE FOODS|MARIANO|JEWEL.OSCO|TRADER JOE|'
    r'WALGREEN|TARGET|COSTCO|AMC |MARRIOTT|HYATT|HILTON)\b', re.I)


def norm(s):
    s = re.sub(r'[^a-z0-9]+', ' ', (s or '').lower())
    return ' '.join(NOISE.sub(' ', s).split())


def osm_venues(city, limit=12000):
    """Pull restaurants/cafes for a city.

    Do NOT pin admin_level=8. It is right for Chicago but wrong for consolidated
    city-counties and boroughs, and pinning it silently loses most of the city:
    San Francisco returns 372 venues at level 8 and 3,823 unpinned, New York
    returns nothing at level 8 and 27,972 unpinned. Try the pinned query first
    because it is the most precise, then fall back to unpinned and keep whichever
    found more.
    """
    def run(level_clause):
        q = ('[out:json][timeout:240];'
             'area["name"="%s"]["boundary"="administrative"]%s->.a;'
             '(node["amenity"~"^(restaurant|fast_food|cafe)$"](area.a);'
             ' way["amenity"~"^(restaurant|fast_food|cafe)$"](area.a););'
             'out tags %d;' % (city, level_clause, limit))
        for ep in OVERPASS:
            try:
                r = requests.post(ep, data={'data': q}, timeout=360, headers=UA)
                if r.status_code == 200:
                    return r.json().get('elements', [])
            except Exception:
                continue
        return []

    pinned = run('["admin_level"="8"]')
    loose = run('') if len(pinned) < 3000 else []
    return loose if len(loose) > len(pinned) else pinned


def civic_rows(city):
    cfg = CIVIC.get(city)
    if not cfg:
        return [], {}
    base = 'https://' + cfg['domain'] + '/resource'
    today = time.strftime('%Y-%m-%d')
    sel = cfg.get('select',
                  'account_number,legal_name,doing_business_as_name,address,zip_code')
    params = {'$select': sel, '$limit': 50000}
    if cfg.get('where'):
        params['$where'] = cfg['where'].format(today=today)
    rows, off = [], 0
    while True:
        params['$offset'] = off
        try:
            j = requests.get(base + '/' + cfg['licences'] + '.json',
                             params=params, headers=UA, timeout=240).json()
        except Exception:
            break
        if not isinstance(j, list) or not j:
            break
        rows += j
        off += 50000
        if len(j) < 50000:
            break
    return rows, cfg


def fetch_owners(cfg, accts):
    base = 'https://' + cfg['domain'] + '/resource/' + cfg['owners'] + '.json'
    out = collections.defaultdict(list)
    accts = list(accts)
    for i in range(0, len(accts), 150):
        inl = ','.join("'" + a + "'" for a in accts[i:i + 150])
        try:
            for o in requests.get(base, params={'$where': 'account_number in(%s)' % inl,
                                                '$limit': 2000}, headers=UA, timeout=180).json():
                if o.get('owner_first_name') and o.get('owner_last_name'):
                    out[o['account_number']].append(o)
        except Exception:
            continue
        time.sleep(0.2)
    return out


ENT_SUFFIX_RE = re.compile(
    r'\b(LLC|L\.L\.C|INC|CORP|LTD|LP|CO|COMPANY|ASSOC|GROUP|HOLDINGS|ENTERPRISES|TRUST)\b',
    re.I)


def looks_human(v):
    v = (v or '').strip()
    if not v or ENT_SUFFIX_RE.search(v):
        return False
    if not re.fullmatch(r"[A-Za-z][A-Za-z.'\- ]{3,44}", v):
        return False
    return 1 <= v.count(' ') <= 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--city', default='Chicago')
    ap.add_argument('-o', '--out', default='independents.csv')
    ap.add_argument('--min-units', type=int, default=1)
    ap.add_argument('--max-units', type=int, default=20)
    ap.add_argument('--require-domain', action='store_true',
                    help='keep only rows with a real website (what enrichment needs)')
    ap.add_argument('--osm-only', action='store_true',
                    help='skip civic owner data; business-level rows only')
    a = ap.parse_args()

    cfg = CIVIC.get(a.city)
    osm_only = a.osm_only or cfg is None
    if cfg is None and not a.osm_only:
        print('no owner source wired for %s, running OSM-only '
              '(real venue and real domain, no owner name).' % a.city)

    venues = osm_venues(a.city)
    sites = {}
    osm_ref = {}        # name -> the OSM element the email tag was read from
    for v in venues:
        t = v.get('tags', {})
        if t.get('brand') or t.get('brand:wikidata'):
            continue
        if CHAINS.search(t.get('name', '') or ''):
            continue
        n = norm(t.get('name', ''))
        if len(n) > 3 and (t.get('website') or t.get('contact:website')):
            sites.setdefault(n, t)
            osm_ref.setdefault(n, provenance.osm_url(v.get('type'), v.get('id')))
    print('OSM venues: %d, independent with a website: %d' % (len(venues), len(sites)))

    def venue_row(t, extra):
        site = t.get('website') or t.get('contact:website') or ''
        full = site if site.startswith('http') else 'https://' + site
        dom = urlparse(full).netloc.lower().replace('www.', '')
        r = {'first_name': '', 'last_name': '', 'title': '',
             'dba': t.get('name', ''), 'company_name': '', 'domain': dom,
             'website': site, 'address': '', 'zip': '', 'city': a.city,
             'unit_count': 1, 'email': t.get('email') or t.get('contact:email') or '',
             'phone': t.get('phone') or t.get('contact:phone') or '',
             'cuisine': t.get('cuisine', '')}
        # An OSM tag is a volunteer's record, not the business publishing the
        # address itself, so it can never show the page carried no notice.
        r.update(provenance.stamp(osm_ref.get(norm(t.get('name', ''))),
                                  'osm_tag', 'n/a') if r['email']
                 else provenance.blank())
        r.update(extra)
        return r

    rows = []
    if osm_only:
        for n, t in sites.items():
            r = venue_row(t, {})
            if a.require_domain and not r['domain']:
                continue
            rows.append(r)
    else:
        lic, cfg = civic_rows(a.city)
        print('licence rows: %d' % len(lic))
        dba_col = cfg.get('dba_col', 'doing_business_as_name')
        owner_col = cfg.get('owner_col', '')

        by_ent = collections.defaultdict(set)
        for l in lic:
            ln = (l.get('legal_name') or (l.get(owner_col) if owner_col else '') or '').strip().upper()
            ad = (l.get('address') or l.get('full_business_address')
                  or l.get('businessaddress') or '').strip().upper()
            if ln and ad:
                by_ent[ln].add(ad)

        matched = {}
        for l in lic:
            n = norm(l.get(dba_col, ''))
            if n in sites:
                matched.setdefault(n, (l, sites[n]))
        print('venue matched to a licence: %d' % len(matched))

        owners = {}
        if cfg.get('owners'):
            accts = {l.get('account_number') for l, _ in matched.values()
                     if l.get('account_number')}
            owners = fetch_owners(cfg, accts)

        for n, (l, t) in matched.items():
            ln = (l.get('legal_name') or (l.get(owner_col) if owner_col else '') or '').strip().upper()
            units = len(by_ent.get(ln, set())) or 1
            if not (a.min_units <= units <= a.max_units):
                continue
            first = last = title = ''
            if cfg.get('owners'):
                cand = owners.get(l.get('account_number')) or []
                if not cand:
                    continue
                o = cand[0]
                first = o['owner_first_name'].title()
                last = o['owner_last_name'].title()
                title = o.get('owner_title', '')
            else:
                raw = (l.get(owner_col) or '').strip()
                if not looks_human(raw):
                    continue
                bits = raw.split()
                first, last = bits[0].title(), bits[-1].title()
            r = venue_row(t, {
                'first_name': first, 'last_name': last, 'title': title,
                'dba': l.get(dba_col, '') or t.get('name', ''),
                'company_name': l.get('legal_name', '') or ln,
                'address': (l.get('address') or l.get('full_business_address')
                            or l.get('businessaddress') or ''),
                'zip': (l.get('zip_code') or l.get('business_zip') or l.get('zip') or ''),
                'unit_count': units})
            if a.require_domain and not r['domain']:
                continue
            if (CHAINS.search(r['dba'] or '') or CHAINS.search(r['company_name'] or '')
                    or CHAINS.search(r['domain'] or '')):
                continue
            rows.append(r)

    # one row per domain: a venue with several licences is still one prospect
    seen = {}
    for r in rows:
        seen.setdefault(r['domain'] or r['dba'], r)
    rows = sorted(seen.values(), key=lambda r: -r['unit_count'])

    if not rows:
        raise SystemExit('no rows produced for %s' % a.city)
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    named = sum(1 for r in rows if r['first_name'])
    free = sum(1 for r in rows if r['email'])
    print('')
    print('%d prospects -> %s' % (len(rows), a.out))
    print('  with an owner name  : %d (%.0f%%)' % (named, 100.0 * named / len(rows)))
    print('  email already in OSM: %d' % free)
    print('')
    print('next, cheapest first:')
    print('  restaurant_email.py %s --site-col website   # free, 44%% measured' % a.out)
    if named:
        print('  enrich.py %s --provider fullenrich --limit 50   # 60%% measured' % a.out)


if __name__ == '__main__':
    main()
