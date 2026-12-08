"""Find SkyTab and SpotOn online storefronts through Google (Apify).

Neither platform publishes a list we can read, and the Wayback sweep found
534. Google indexes many more: a 4-query test on 2026-11-17 returned 40
storefronts, all new to us, for $0.01.

  python pipeline/storefront_search.py --cities 3 --dry-run   # show queries
  python pipeline/storefront_search.py --cities 100 --pages 2 # run

Cost (live price 2026-11-17): $0.0025 a Google results page, so 100 cities
x 2 platforms x 2 pages is about $1.00. Hard cap passed to Apify.
Writes build/storefronts_google.csv (platform, store key, name, city, url),
deduped against what we already know. Never asks for phone numbers.
"""
import argparse
import csv
import glob
import os
import re
import sys

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
OUT = os.path.join(ROOT, 'build', 'storefronts_google.csv')
ACTOR = 'apify~google-search-scraper'
PRICE_PER_PAGE = 0.0025

CITIES = """New York|Los Angeles|Chicago|Houston|Phoenix|Philadelphia|San Antonio|San Diego|Dallas|Austin
Jacksonville|Fort Worth|San Jose|Columbus|Charlotte|Indianapolis|San Francisco|Seattle|Denver|Oklahoma City
Nashville|Washington|El Paso|Las Vegas|Boston|Detroit|Louisville|Portland|Memphis|Baltimore
Milwaukee|Albuquerque|Tucson|Fresno|Sacramento|Mesa|Atlanta|Kansas City|Colorado Springs|Omaha
Raleigh|Miami|Virginia Beach|Long Beach|Oakland|Minneapolis|Tulsa|Bakersfield|Tampa|Arlington
Wichita|Aurora|New Orleans|Cleveland|Honolulu|Anaheim|Henderson|Orlando|Lexington|Stockton
Riverside|Corpus Christi|Irvine|Cincinnati|Santa Ana|Newark|Saint Paul|Pittsburgh|Greensboro|Durham
Lincoln|Jersey City|Plano|Anchorage|North Las Vegas|St. Louis|Madison|Chandler|Gilbert|Reno
Buffalo|Chula Vista|Fort Wayne|Lubbock|Toledo|St. Petersburg|Laredo|Irving|Chesapeake|Glendale
Winston-Salem|Scottsdale|Garland|Boise|Norfolk|Spokane|Richmond|Fremont|Huntsville|Birmingham""".replace('\n', '|').split('|')

# Run 2 (2026-11-19): the next US cities by population, roughly 101-250.
CITIES2 = """Santa Clarita|Hialeah|Baton Rouge|Rochester|Tacoma|San Bernardino|Modesto|Fontana|Des Moines|Moreno Valley
Fayetteville|Oxnard|Yonkers|Worcester|Glendale CA|Huntington Beach|Montgomery|Amarillo|Little Rock|Akron
Columbus GA|Augusta|Grand Rapids|Shreveport|Salt Lake City|Overland Park|Tallahassee|Grand Prairie|Mobile|Knoxville
Worcester|Brownsville|Newport News|Tempe|Providence|Santa Rosa|Chattanooga|Oceanside|Fort Lauderdale|Rancho Cucamonga
Port St. Lucie|Ontario|Vancouver WA|Sioux Falls|Peoria|Elk Grove|Pembroke Pines|Salem|Corona|Eugene
McKinney|Fort Collins|Lancaster|Cary|Palmdale|Hayward|Springfield|Pasadena|Macon|Pomona
Alexandria|Escondido|Sunnyvale|Lakewood|Kansas City KS|Hollywood FL|Clarksville|Torrance|Rockford|Joliet
Paterson|Bridgeport|Naperville|Savannah|Mesquite|Syracuse|Killeen|Orange|McAllen|Fullerton
Bellevue|Dayton|Miramar|Olathe|Thornton|Waco|Murfreesboro|Denton|West Valley City|Midland
Carrollton|Roseville|Warren|Charleston|Hampton|Surprise|Columbia|Coral Springs|Sterling Heights|Gainesville
Cedar Rapids|Visalia|New Haven|Stamford|Concord|Elizabeth|Athens|Thousand Oaks|Lafayette|Simi Valley
Topeka|Norman|Fargo|Wilmington|Abilene|Odessa|Pearland|Victorville|Hartford|Vallejo
Allentown|Berkeley|Richardson|Arvada|Ann Arbor|Cambridge|Sugar Land|Lansing|Evansville|College Station
Fairfield|Clearwater|Beaumont|Independence|Provo|West Jordan|Murrieta|Palm Bay|El Monte|Carlsbad
Charleston SC|Temecula|Clovis|Meridian|Westminster|Costa Mesa|High Point|Manchester|Pueblo|Lakeland""".replace('\n', '|').split('|')

# Run 3 (2026-12-07): smaller towns, about 100k-200k people, not in lists 1-2.
# A 50-town test first (Ahmed's yes, $0.25) to measure new storefronts per town.
CITIES3 = """Frisco|Cape Coral|Round Rock|League City|Allen|Lewisville|Tyler|Edinburg|San Angelo|Wichita Falls
Broken Arrow|Las Cruces|Boulder|Greeley|Longmont|Gresham|Hillsboro|Bend|Nampa|Billings
Green Bay|Kenosha|Davenport|South Bend|Sandy Springs|Roswell|Lee's Summit|Goodyear|Yuma|West Palm Beach
Pompano Beach|Boca Raton|Deltona|Palm Coast|Jurupa Valley|Rialto|Antioch|Downey|Ventura|Santa Maria
Daly City|San Mateo|Burbank|El Cajon|Lowell|Waterbury|Erie|Scranton|Asheville|Greenville
Tuscaloosa|Hoover|Bowling Green|Fort Smith|Lake Charles|Gulfport|Missoula|Johnson City|Myrtle Beach|Reading""".replace('\n', '|').split('|')

PLATFORMS = {'skytab': 'site:online.skytab.com', 'spoton': 'site:order.spoton.com'}


def token():
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('APIFY_TOKEN='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('APIFY_TOKEN missing')


def key(url):
    m = re.search(r'online\.skytab\.com/(?:s/)?([A-Za-z0-9_-]+)', url) or \
        re.search(r'order\.spoton\.com/([^/?#]+)', url)
    return m.group(1).lower() if m else None


def known_keys():
    keys = set()
    pats = glob.glob(os.path.join(ROOT, 'data', '**', '*storefront*'), recursive=True) + \
        glob.glob(os.path.join(ROOT, 'build', '*storefront*'))
    for f in pats:
        if f == OUT or os.path.isdir(f):
            continue
        for line in open(f, encoding='utf-8', errors='ignore'):
            for u in re.findall(r'https?://(?:online\.skytab\.com|order\.spoton\.com)/[^\s",]+', line):
                k = key(u)
                if k:
                    keys.add(k)
    return keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cities', type=int, default=100)
    ap.add_argument('--pages', type=int, default=2)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--run2', action='store_true', help='use the second city list')
    ap.add_argument('--run3', action='store_true', help='use the third (small town) list')
    a = ap.parse_args()
    cities = list(dict.fromkeys(CITIES3 if a.run3 else CITIES2 if a.run2 else CITIES))
    if a.run3:   # never repeat a town already searched in lists 1-2
        done = {c.lower() for c in CITIES + CITIES2}
        cities = [c for c in cities if c.lower() not in done]
    queries = ['%s "%s"' % (p, c) for c in cities[:a.cities] for p in PLATFORMS.values()]
    cost = len(queries) * a.pages * PRICE_PER_PAGE
    print('%d queries x %d pages, about $%.2f' % (len(queries), a.pages, cost))
    if a.dry_run:
        print('\n'.join(queries[:6]))
        return
    tok = token()
    run = requests.post('https://api.apify.com/v2/acts/%s/runs' % ACTOR,
                        params={'token': tok, 'maxTotalChargeUsd': max(0.5, round(cost * 1.3, 2))},
                        json={'queries': '\n'.join(queries), 'maxPagesPerQuery': a.pages,
                              'resultsPerPage': 100}, timeout=60).json()['data']
    print('run', run['id'])
    import time
    while True:
        st = requests.get('https://api.apify.com/v2/actor-runs/%s' % run['id'],
                          params={'token': tok}, timeout=60).json()['data']
        if st['status'] not in ('READY', 'RUNNING'):
            break
        time.sleep(20)
    print('status', st['status'], 'cost $%.2f' % (st.get('usageTotalUsd') or 0))
    items = requests.get('https://api.apify.com/v2/datasets/%s/items' % st['defaultDatasetId'],
                         params={'token': tok, 'clean': 1}, timeout=120).json()
    known, seen, rows = known_keys(), set(), []
    for it in items:
        for o in it.get('organicResults', []):
            u = o.get('url') or ''
            k = key(u)
            if not k or k in seen or k in known:
                continue
            seen.add(k)
            plat = 'skytab' if 'skytab' in u else 'spoton'
            m = re.search(r'order\.spoton\.com/[^/]+/([a-z-]+)-([a-z]{2})/', u)
            city = '%s, %s' % (m.group(1).replace('-', ' ').title(), m.group(2).upper()) if m else ''
            title = re.sub(r'^Order (from|online from)\s+', '', o.get('title') or '').strip()
            rows.append({'platform': plat, 'store_key': k, 'name': title, 'city': city,
                         'query': (it.get('searchQuery') or {}).get('term', ''), 'url': u})
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['platform', 'store_key', 'name', 'city', 'query', 'url'])
        w.writeheader()
        w.writerows(rows)
    print('%d new storefronts (%d already known skipped) -> %s' % (len(rows), len(known), OUT))


if __name__ == '__main__':
    sys.exit(main())
