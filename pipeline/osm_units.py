"""Count each operator's locations nationwide from the OpenStreetMap download.

Input:  data/locations/osm_us_food/*.csv  (from osm_us_food.py)
        master_with_copy.csv              (rows to count)
Output: data/locations/osm_units.csv      (website, restaurant, units_osm,
                                           method, evidence)

A venue counts as one of this operator's locations when either:

  domain  its OSM website is on the operator's own domain. Strong: the site
          ties it to the operator wherever it is.
  name    its name normalises to the operator's name AND it is in a state where
          the operator already has a domain match or its own row sits. A name
          alone is weak ("Border Grill" exists in more than one place), so it is
          anchored to where we know this operator trades.

Two entries within ~100m (lat/lon rounded to 3 decimals) are the same store:
OSM often maps one restaurant as both a point and a building outline.

Measured before the full run (2026-09-15, one query per brand): American
Flatbread 6, Breads Bakery 5, Capital Ale House 4, 5411 Empanadas 3. All four
fail the 3+ rule on our metro count.

  python osm_units.py                  # every row with a website (default)
  python osm_units.py --failing-only   # only rows failing the rule (debugging)
"""
import csv, glob, os, re, sys, collections
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from location_rules import site_matches_name, _fuzzy, _label, _verified_owners

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'data', 'locations', 'osm_us_food')
OUT = os.path.join(ROOT, 'data', 'locations', 'osm_units.csv')

GENERIC_NAMES = {'pizza', 'cafe', 'coffee', 'bakery', 'deli', 'grill', 'kitchen',
                 'tacos', 'sushi', 'ramen', 'pho', 'bar', 'pub', 'diner', 'bistro',
                 'restaurant', 'burger', 'burgers', 'bbq', 'thai', 'wings'}
SUFFIX = re.compile(r'\s*(\||\(| - | – | — | at | @ ).*$', re.I)


def host(url):
    u = (url or '').strip().lower()
    if not u:
        return ''
    h = urlparse(u if '//' in u else '//' + u).netloc.split(':')[0]
    return h[4:] if h.startswith('www.') else h


def norm_name(name):
    n = SUFFIX.sub('', (name or '').lower())
    n = n.replace('&', ' and ').replace("'", '').replace('’', '')
    n = re.sub(r'[^a-z0-9 ]', ' ', n)
    n = re.sub(r'\b(the|restaurant|inc|llc|co)\b', ' ', n)
    return ' '.join(n.split())


def distinctive(n):
    words = n.split()
    return len(n) >= 6 and not all(w in GENERIC_NAMES for w in words)


def spot(v):
    try:
        return (round(float(v['lat']), 3), round(float(v['lon']), 3))
    except (TypeError, ValueError):
        return ('addr', v.get('postcode', ''), v.get('housenumber', ''), v.get('street', '').lower())


def main():
    files = sorted(glob.glob(os.path.join(SRC, '*.csv')))
    if not files:
        sys.exit('no OSM files yet in %s' % SRC)
    by_host, by_name = collections.defaultdict(list), collections.defaultdict(list)
    n_venues = 0
    for f in files:
        for v in csv.DictReader(open(f, encoding='utf-8')):
            n_venues += 1
            h = host(v['website'])
            if h:
                by_host[h].append(v)
            nn = norm_name(v['name'])
            if nn:
                by_name[nn].append(v)
    print('%d venues from %d states' % (n_venues, len(files)))

    rows = list(csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig')))
    # Every row with a website, always. Counting only rows that currently fail
    # was a feedback loop: a row lifted by the previous run now passes, drops
    # out of this run's output, and loses its count on the next rebuild
    # (154 lifts became 4 on 2026-09-16). A count can only raise units_seen,
    # so counting everyone is safe.
    if '--failing-only' in sys.argv:
        rows = [r for r in rows if r.get('sequence')
                and 'outside ICP' in (r.get('blocked_reason') or '')]
    targets = {}
    for r in rows:
        if r.get('website'):
            targets.setdefault(host(r['website']), r)

    out = []
    for h, r in targets.items():
        dom = by_host.get(h, [])
        # The row's website can belong to another brand: 'Hibachi Express'
        # pointed at miloshamburgers.com and got Milo's 10 stores. Same guard
        # as the site count; if the site isn't theirs, only name matches count.
        # A site match alone is not enough either: 'Hibachi Express' had its
        # email on miloshamburgers.com too, so site and email agreed, but the
        # row's NAME is wrong and the copy would greet Milo's as Hibachi
        # Express. The domain method needs the name to match the site as well,
        # unless the owner was verified by hand.
        if dom and not (h in _verified_owners()
                        or (site_matches_name(r.get('restaurant'), r.get('website'), r.get('domain'))
                            and _fuzzy(r.get('restaurant'), _label(r.get('website'))))):
            dom = []
        # Name-only matching, tightened 2026-09-16 after an audit of the first
        # full run:
        #   - 'The Friendly Toast' was counted for a row whose site and inbox
        #     are Cork DC's. The row's own name has to match its site first.
        #   - 'Crossroads Cafe' and 'Cielito Lindo' are common enough that a
        #     same-state match can be an unrelated restaurant. A same-name
        #     venue now has to sit in the row's own city, or in a city where
        #     the operator already has a website-matched store. Venues with no
        #     city in OSM cannot be placed, so they do not count by name.
        nn = norm_name(r.get('restaurant'))
        named = []
        row_is_consistent = (h in _verified_owners()
                             or _fuzzy(r.get('restaurant'), _label(r.get('website'))))
        if nn and distinctive(nn) and row_is_consistent:
            cities = {(v['city'] or '').strip().lower() for v in dom if v.get('city')}
            if r.get('city'):
                cities.add(r['city'].strip().lower())
            cities.discard('')
            named = [v for v in by_name.get(nn, [])
                     if (v.get('city') or '').strip().lower() in cities]
        spots, evidence = {}, []
        for method, group in (('domain', dom), ('name', named)):
            for v in group:
                k = spot(v)
                if k not in spots:
                    spots[k] = method
                    evidence.append('%s, %s %s' % (v['city'] or '?', v['state'], v['postcode'] or ''))
        if not spots:
            continue
        methods = set(spots.values())
        out.append({'website': r['website'], 'restaurant': r['restaurant'],
                    'units_osm': len(spots),
                    'method': '+'.join(sorted(methods)),
                    'evidence': ' | '.join(evidence[:8])})

    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['website', 'restaurant', 'units_osm', 'method', 'evidence'])
        w.writeheader()
        w.writerows(sorted(out, key=lambda x: -x['units_osm']))
    dist = collections.Counter(min(x['units_osm'], 3) for x in out)
    print('%d of %d operators found in OSM -> %s' % (len(out), len(targets), OUT))
    print('  1: %d   2: %d   3+: %d' % (dist[1], dist[2], dist[3]))
    print('  3+ by method:', collections.Counter(x['method'] for x in out if x['units_osm'] >= 3).most_common())


if __name__ == '__main__':
    main()
