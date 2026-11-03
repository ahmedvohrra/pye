"""Build a metro's independent list from the nationwide OpenStreetMap file.

`independents.py` asks Overpass for a city by its administrative boundary. That
is right for a city that is a city, and wrong for Las Vegas: the Strip is not in
Las Vegas. It sits in Paradise and Winchester, unincorporated townships in Clark
County, so the boundary query returns the suburbs and misses the reason anyone
asked about Vegas in the first place.

The nationwide download is already on disk and has lat/lon on every venue, so a
box drawn around the valley catches all of it -- Las Vegas, North Las Vegas,
Henderson, Paradise, Spring Valley, Enterprise, Summerlin, and the 1,296 venues
whose city tag is simply blank, which a name-based filter loses entirely.

Output matches `<metro>_independents.csv`, so `harvest_metro.py` picks it up
unchanged and build_master reads the result like any other metro.

  python metro_from_osm.py --state NV --metro las_vegas \\
      --box 35.95,-115.40,36.35,-114.90

Dropped on purpose, and what each rule is for:

  brand_wikidata    a national chain. Head office buys the kiosks.
  CHAINS            the same, for venues OSM has not tagged as a brand
  PLATFORMS         a "website" that is really Facebook, DoorDash or Linktree.
                    It is not their site, so nothing can be read off it.
  CASINOS           a Strip restaurant whose website is the casino's. The
                    property picks the POS, not the restaurant, and one host
                    covering thirty venues is not thirty prospects.
  no website        there is nothing to scrape an address or a POS from.

Branches are NOT deduped. build_master counts rows per domain to get
units_seen, so one row per branch is what makes a multi-location operator
visible to Jegil's 3+ rule.
"""
import argparse
import collections
import csv
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
SRC = os.path.join(ROOT, 'data', 'locations', 'osm_us_food')
sys.path.insert(0, HERE)

from independents import CHAINS                              # noqa: E402
from osm_discover import PLATFORMS, is_platform              # noqa: E402

# Hotel and casino groups. A restaurant inside one of these is a real
# restaurant, but its website is the property's, its POS is the property's, and
# whoever answers that inbox cannot buy a kiosk.
CASINOS = ('caesars.com', 'mgmresorts.com', 'venetian.com', 'wynnlasvegas.com',
           'cosmopolitanlasvegas.com', 'palms.com', 'stationcasinos.com',
           'treasureisland.com', 'circusreno.com', 'goldennugget.com',
           'thestrat.com', 'resortsworldlasvegas.com', 'fontainebleau.com',
           'saharavegas.com', 'plazahotelcasino.com', 'boydgaming.com',
           'hardrockhotel.com', 'westgateresorts.com', 'tropicana.net',
           'aria.com', 'bellagio.com', 'mandalaybay.com', 'luxor.com',
           'excalibur.com', 'nynyhotelcasino.com', 'parkmgm.com',
           'mirage.com', 'delanolasvegas.com', 'vdara.com',
           'ncgcasino.com', 'redrockcasino.com', 'greenvalleyranch.com')

# The header harvest_metro.py and build_master.py expect. Columns we cannot
# fill from OSM are written blank on purpose: a blank says "this step has not
# run on this row", which is the convention the rest of the pipeline uses.
HEADER = ['first_name', 'last_name', 'title', 'dba', 'company_name', 'domain',
          'website', 'address', 'zip', 'city', 'state', 'unit_count', 'email',
          'phone', 'cuisine']


def host(url):
    try:
        h = urlparse(url if '://' in url else 'http://' + url).netloc.lower()
    except ValueError:
        return ''
    return h[4:] if h.startswith('www.') else h


def is_casino(h):
    return any(h == c or h.endswith('.' + c) for c in CASINOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--state', required=True, help='two-letter code, e.g. NV')
    ap.add_argument('--metro', required=True, help='file prefix, e.g. las_vegas')
    ap.add_argument('--box', required=True,
                    help='south,west,north,east in decimal degrees')
    ap.add_argument('-o', '--out', default='')
    a = ap.parse_args()

    south, west, north, east = [float(x) for x in a.box.split(',')]
    src = os.path.join(SRC, a.state.upper() + '.csv')
    if not os.path.exists(src):
        sys.exit('no OSM file at %s' % src)

    rows = list(csv.DictReader(open(src, encoding='utf-8-sig')))
    drop = collections.Counter()
    out, hosts = [], collections.Counter()
    for r in rows:
        try:
            lat, lon = float(r['lat']), float(r['lon'])
        except (TypeError, ValueError):
            continue
        if not (south < lat < north and west < lon < east):
            continue
        drop['in the box'] += 1

        name = (r.get('name') or '').strip()
        site = (r.get('website') or '').strip()
        if not site:
            drop['no website'] += 1
            continue
        if r.get('brand_wikidata'):
            drop['national chain (OSM brand tag)'] += 1
            continue
        if name and CHAINS.search(name):
            drop['national chain (by name)'] += 1
            continue
        h = host(site)
        if not h:
            drop['unreadable website'] += 1
            continue
        if is_platform(h):
            drop['website is a platform, not theirs'] += 1
            continue
        if is_casino(h):
            drop['website belongs to the casino'] += 1
            continue

        hosts[h] += 1
        addr = ' '.join(x for x in (r.get('housenumber'), r.get('street')) if x)
        out.append({'dba': name, 'website': site, 'domain': h,
                    'address': addr, 'zip': r.get('postcode') or '',
                    'city': r.get('city') or '', 'state': a.state.upper(),
                    'first_name': '', 'last_name': '', 'title': '',
                    'company_name': '', 'unit_count': '', 'email': '',
                    'phone': '', 'cuisine': r.get('amenity') or ''})

    # Every branch is kept, deliberately, even though it means fetching the
    # same site several times.
    #
    # The first version of this script deduped by domain, which looked tidier
    # and quietly broke the thing Jegil's rule turns on. build_master computes
    # units_seen by COUNTING ROWS PER DOMAIN across the harvest files, so a
    # nine-store operator that appears once reads as a single location and
    # fails the 3+ test. Deduping here would have thrown away exactly the
    # operators worth mailing -- dontortaco.com, ptstaverns.com, puttersvegas
    # -- while keeping every one-off cafe.
    #
    # dedupe_business.py collapses the duplicate contacts afterwards, which is
    # where that belongs, and it does it after the count has been taken.
    uniq = out

    dst = a.out or os.path.join(ROOT, 'data', 'raw',
                                a.metro + '_independents.csv')
    with open(dst, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=HEADER, extrasaction='ignore')
        w.writeheader()
        w.writerows(uniq)

    print('%d venues in the box' % drop.pop('in the box'))
    for k, v in drop.most_common():
        print('   dropped  %-38s %5d' % (k, v))
    print('%d venues kept, %d distinct sites -> %s'
          % (len(uniq), len(hosts), os.path.relpath(dst, ROOT)))
    multi = [(h, n) for h, n in hosts.most_common(10) if n >= 3]
    if multi:
        print('operators that already clear the 3+ rule on branch count alone:')
        for h, n in multi:
            print('   %-44s %d' % (h, n))


if __name__ == '__main__':
    main()
