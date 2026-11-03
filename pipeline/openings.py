"""Find restaurants that just opened, from city licence records.

Why this exists: the "opening a location" sequence was built on a franchise
disclosure document. That document is issued once a year. The Dunkin' one we
used was issued 26 March 2026 and its data is "as of 27 December 2025", so by
September it is eight and a half months stale on a signal whose entire value is
timing. A build-out takes six to twelve months, so a good share of those people
have already opened, and telling them "you're opening a new location" tells them
we did not check.

City licence registers do not have that problem. A new retail food licence is
issued days before or after a restaurant opens, the data updates daily, and it
is free.

    source                  freshness      annual volume (Chicago)
    franchise disclosure    ~9 months      one filing
    city licence register   ~2 days        ~1,000 new food licences

One more advantage that is easy to miss: this signal needs only a licence date,
not an owner name. Owner names are the scarce field that limited the civic route
before (most cities publish none). Openings work anywhere a city publishes
licences at all, which is far more cities.

The honest limitation: a restaurant licensed last week may not have a website
yet, and the whole email-discovery route runs through the website. So the
freshest rows are the hardest to reach. Run it and measure rather than assuming.

    python openings.py --city chicago --days 90 -o ../data/openings/openings_chicago.csv
    python openings.py --coverage
"""
import argparse
import csv
import collections
import datetime
import json
import time
import urllib.parse
import urllib.request

# Socrata portals, no key required. Each entry says which dataset to read and
# how that city names the fields, because they are not consistent.
CITIES = {
    'chicago': {
        'url': 'https://data.cityofchicago.org/resource/r5kz-chrr.json',
        'where': ("license_description='Retail Food Establishment' "
                  "AND application_type='ISSUE'"),
        'date_field': 'date_issued',
        'name': 'doing_business_as_name',
        'legal': 'legal_name',
        'address': 'address',
        'city_value': 'Chicago',
        'zip': 'zip_code',
    },
    'new_orleans': {
        'url': 'https://data.nola.gov/resource/browse.json',
        'where': "businesstype like '%Restaurant%'",
        'date_field': 'licensedate',
        'name': 'businessname',
        'legal': 'ownername',
        'address': 'address',
        'city_value': 'New Orleans',
        'zip': 'zip',
    },
}


def fetch(city_key, days, limit, attempts=4):
    """Socrata 500s intermittently on this dataset, so retry before giving up.
    A one-off server error is not the same as 'no openings this month', and
    treating it as such would silently hide the whole signal."""
    c = CITIES[city_key]
    since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    where = "{} AND {} > '{}'".format(c['where'], c['date_field'], since)
    q = urllib.parse.urlencode({'$where': where, '$limit': limit,
                                '$order': c['date_field'] + ' DESC'})
    url = c['url'] + '?' + q
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(
                url, headers={'User-Agent': 'pye-openings/1.0'})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r), c
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def normalise(rows, c, city_key):
    out = []
    for r in rows:
        d = (r.get(c['date_field']) or '')[:10]
        name = (r.get(c['name']) or r.get(c['legal']) or '').strip()
        if not name:
            continue
        out.append({
            'dba': name,
            'company_name': (r.get(c['legal']) or '').strip(),
            'address': (r.get(c['address']) or '').strip(),
            'city': c['city_value'],
            'zip': (r.get(c['zip']) or '').strip(),
            'metro': city_key,
            'opened_on': d,
            'days_since_licence': (datetime.date.today()
                                   - datetime.date.fromisoformat(d)).days if d else '',
            'signal': 'new food licence issued {}'.format(d),
            'sequence': 'D - opening a location',
            'source': 'city_licence',
            'website': '',
            'email': '',
        })
    return out


# Chains and non-restaurants that slip through a licence filter. A licence file
# does not know the difference between a corner store and a restaurant.
import re
SKIP = re.compile(
    r'\b(7.?eleven|walgreens|cvs|target|costco|mariano|jewel.?osco|trader joe|'
    r'whole foods|aldi|dollar (general|tree)|family dollar|gas|fuel|bp |shell|'
    r'citgo|marathon|liquor|tobacco|smoke shop|vape|pharmacy|grocery|market'
    r'|convenience|hotel|hospital|school|university|daycare|nursing)\b', re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--city', default='chicago', choices=sorted(CITIES) + ['all'])
    ap.add_argument('--days', type=int, default=90)
    ap.add_argument('--limit', type=int, default=5000)
    ap.add_argument('-o', '--out', default='openings.csv')
    ap.add_argument('--coverage', action='store_true')
    a = ap.parse_args()

    if a.coverage:
        print('cities wired up:')
        for k, v in sorted(CITIES.items()):
            print('  {:14s} {}'.format(k, v['url']))
        print('\nAdding a city means finding its Socrata licence dataset and naming')
        print('its fields. It does NOT need the city to publish owner names, which')
        print('is what limited the civic-resolve route.')
        return

    keys = sorted(CITIES) if a.city == 'all' else [a.city]
    rows = []
    for k in keys:
        try:
            raw, c = fetch(k, a.days, a.limit)
        except Exception as e:
            print('  {}: failed ({})'.format(k, type(e).__name__))
            continue
        norm = normalise(raw, c, k)
        kept = [r for r in norm if not SKIP.search(r['dba'] + ' ' + r['company_name'])]
        print('  {:14s} {:5d} new licences, {:5d} after dropping non-restaurants'
              .format(k, len(norm), len(kept)))
        rows.extend(kept)

    if not rows:
        print('nothing found')
        return

    rows.sort(key=lambda r: r['opened_on'], reverse=True)
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print('\n{} openings in the last {} days -> {}'.format(len(rows), a.days, a.out))
    by = collections.Counter(r['opened_on'][:7] for r in rows)
    print('by month: ' + ', '.join('{}={}'.format(k, v) for k, v in sorted(by.items())))
    print('\nmost recent:')
    for r in rows[:6]:
        print('  {}  {:34s} {}'.format(r['opened_on'], r['dba'][:33], r['address'][:30]))
    print('\nNext: these rows carry no website and no email yet. Run them through')
    print('restaurant_email.py to find one. Expect a lower hit rate than the main')
    print('list, because a restaurant licensed last month may not have a site yet.')


if __name__ == '__main__':
    main()
