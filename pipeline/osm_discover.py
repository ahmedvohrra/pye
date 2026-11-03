"""Find operators that already pass Jegil's 3+ rule and are not in our list yet.

Our list was built city by city and then filtered: we scraped everyone in 11
metros and Jegil's rule removed most of them. This goes the other way. From the
nationwide OpenStreetMap download, group venues by the website they list. A
website shared by 3 to 15 distinct stores is a multi-location operator by
construction, which is the part of the rule that is hardest to prove.

Excluded on purpose:
  - national chains: any venue carrying a brand:wikidata tag, or more than 15
    stores on one site. Corporate chains buy kiosks at head office.
  - "websites" that are really platforms (facebook, instagram, doordash,
    toasttab, square.site, linktr.ee...), which would group unrelated venues.
  - operators already in master_with_copy.csv (matched on domain).

Output: data/locations/osm_new_operators.csv, one row per operator with the
store count and where the stores are. The next step is the usual pipeline on
these sites: POS detection and email scraping.

  python osm_discover.py
"""
import csv, glob, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osm_units import host, spot

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'data', 'locations', 'osm_us_food')
OUT = os.path.join(ROOT, 'data', 'locations', 'osm_new_operators.csv')
MIN_UNITS, MAX_UNITS = 3, 15

PLATFORMS = ('facebook.com', 'instagram.com', 'doordash.com', 'ubereats.com',
             'grubhub.com', 'toasttab.com', 'square.site', 'squareup.com',
             'linktr.ee', 'yelp.com', 'google.com', 'goo.gl', 'business.site',
             'wixsite.com', 'godaddysites.com', 'weebly.com', 'squarespace.com',
             'chownow.com', 'order.online', 'clover.com', 'spoton.com',
             'skytab.com', 'menufy.com', 'slicelife.com', 'beyondmenu.com',
             'tripadvisor.com', 'opentable.com', 'resy.com', 'twitter.com',
             'x.com', 'tiktok.com', 'youtube.com', 'wordpress.com', 'blogspot.com')


def is_platform(h):
    return any(h == p or h.endswith('.' + p) for p in PLATFORMS)


def main():
    files = sorted(glob.glob(os.path.join(SRC, '*.csv')))
    if not files:
        sys.exit('no OSM files yet in %s' % SRC)
    groups = collections.defaultdict(list)
    chain_hosts = set()
    for f in files:
        for v in csv.DictReader(open(f, encoding='utf-8')):
            h = host(v['website'])
            if not h or is_platform(h):
                continue
            if v.get('brand_wikidata'):
                chain_hosts.add(h)
            groups[h].append(v)

    known = {host(r.get('website')) for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))}
    known |= {(r.get('domain') or '').lower() for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))}
    known.discard('')

    out, skipped = [], collections.Counter()
    for h, vs in groups.items():
        spots = {}
        for v in vs:
            spots.setdefault(spot(v), v)
        n = len(spots)
        if n < MIN_UNITS:
            continue
        if h in chain_hosts:
            skipped['national chain (brand:wikidata)'] += 1
            continue
        if n > MAX_UNITS:
            skipped['over %d stores' % MAX_UNITS] += 1
            continue
        if h in known or any(h.endswith('.' + k) for k in known if k):
            skipped['already in our list'] += 1
            continue
        stores = list(spots.values())
        names = collections.Counter(v['name'] for v in stores).most_common(1)[0][0]
        states = collections.Counter(v['state'] for v in stores)
        out.append({'website': 'https://' + h, 'name': names, 'units_osm': n,
                    'states': ' '.join('%s:%d' % kv for kv in states.most_common()),
                    'amenity': collections.Counter(v['amenity'] for v in stores).most_common(1)[0][0],
                    'evidence': ' | '.join('%s, %s %s' % (v['city'] or '?', v['state'], v['postcode'] or '')
                                           for v in stores[:8])})

    out.sort(key=lambda x: (-x['units_osm'], x['name']))
    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['website', 'name', 'units_osm', 'states', 'amenity', 'evidence'])
        w.writeheader()
        w.writerows(out)
    print('%d states read; %d new operators with %d-%d stores -> %s'
          % (len(files), len(out), MIN_UNITS, MAX_UNITS, OUT))
    print('skipped:', dict(skipped))
    print('by type:', collections.Counter(x['amenity'] for x in out).most_common())
    print('by size:', sorted(collections.Counter(x['units_osm'] for x in out).items()))


if __name__ == '__main__':
    main()
