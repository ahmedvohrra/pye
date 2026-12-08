"""Find the restaurant's own website for each storefront found by
storefront_search.py, so emails can be scraped from it for free.

One Google results page per restaurant ("<name>" <city>) through Apify's
google-search-scraper, $0.0025 a page (live price 2026-11-17). Takes the
first organic result that is not a directory, delivery app or social site.

  python pipeline/storefront_websites.py --limit 20 --dry-run
  python pipeline/storefront_websites.py            # all, hard-capped

Writes build/storefronts_websites.csv. Never asks for phone numbers.
"""
import argparse
import csv
import os
import re
import time
from urllib.parse import urlparse

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'build', 'storefronts_google.csv')
OUT = os.path.join(ROOT, 'build', 'storefronts_websites.csv')
PRICE = 0.0025
SKIP = ('yelp.', 'doordash.', 'ubereats.', 'grubhub.', 'tripadvisor.', 'facebook.',
        'instagram.', 'skytab.', 'spoton.', 'toasttab.', 'google.', 'mapquest.',
        'yellowpages.', 'menupix.', 'allmenus.', 'menuweb.', 'restaurantji.',
        'postmates.', 'seamless.', 'slicelife.', 'opentable.', 'tiktok.', 'x.com',
        'twitter.', 'linkedin.', 'zmenu.', 'sirved.', 'order.online', 'chownow.',
        'wanderlog.', 'foursquare.', 'bbb.org', 'nextdoor.', 'groupon.', 'menufy.',
        'clover.', 'square.site', 'beyondmenu.', 'youtube.', 'reddit.', 'roadtrippers.',
        'waze.', 'apple.com', 'restaurantguru.', 'menulog.', 'eat24', 'zomato.')


def token():
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('APIFY_TOKEN='):
            return line.split('=', 1)[1].strip()


def get(url, **kw):
    # the connection here drops for a minute at a time (2026-12-08); the run
    # keeps going on Apify, so retry instead of dying and paying for a rerun
    for t in range(60):          # 30 min; a 7-min outage beat 15 tries on 2026-12-08
        try:
            return requests.get(url, **kw)
        except requests.RequestException:
            time.sleep(30)
    raise SystemExit('Apify unreachable, rerun with --run to collect it (no new spend)')


def city_of(row):
    if row['city']:
        return row['city']
    m = re.search(r'"([^"]+)"', row['query'])
    return m.group(1) if m else ''


GENERIC = {'the', 'and', 'restaurant', 'cafe', 'grill', 'kitchen', 'bar', 'pizza',
           'online', 'order', 'ordering', 'house', 'food', 'bistro', 'eatery', 'llc', 'inc'}


def tokens(name):
    return [t for t in re.findall(r'[a-z0-9]+', name.lower().replace("'", ''))
            if len(t) >= 4 and t not in GENERIC]


def clean_name(n):
    n = re.split(r'\s+[-|]\s+', n)[0]
    n = re.split(r'\s+\d{2,}\s', n)[0]          # drop a street address
    n = re.sub(r'\s+online order\w*$', '', n, flags=re.I)
    return re.sub(r'\s+', ' ', n).strip(' .')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--run', help='attach to a run already started, so it is not paid for twice')
    a = ap.parse_args()
    rows = list(csv.DictReader(open(SRC, encoding='utf-8')))
    seen, todo = set(), []
    for r in rows:
        name = clean_name(r['name'])
        if len(name) < 3:
            continue
        q = '"%s" %s restaurant' % (name, city_of(r))
        if q.lower() in seen:
            continue
        seen.add(q.lower())
        todo.append((q, r))
    if a.limit:
        todo = todo[:a.limit]
    cost = len(todo) * PRICE
    print('%d lookups, about $%.2f' % (len(todo), cost))
    if a.dry_run and not a.run:
        for q, _ in todo[:8]:
            print(' ', q)
        return
    tok = token()
    run = {'id': a.run} if a.run else requests.post('https://api.apify.com/v2/acts/apify~google-search-scraper/runs',
                        params={'token': tok, 'maxTotalChargeUsd': max(0.5, round(cost * 1.15, 2))},
                        json={'queries': '\n'.join(q for q, _ in todo), 'maxPagesPerQuery': 1,
                              'resultsPerPage': 10}, timeout=60).json()['data']
    print('run', run['id'], flush=True)
    while True:
        st = get('https://api.apify.com/v2/actor-runs/%s' % run['id'],
                          params={'token': tok}, timeout=60).json()['data']
        if st['status'] not in ('READY', 'RUNNING'):
            break
        time.sleep(30)
    print('status', st['status'], 'cost $%.2f' % (st.get('usageTotalUsd') or 0))
    items = get('https://api.apify.com/v2/datasets/%s/items' % st['defaultDatasetId'],
                         params={'token': tok, 'clean': 1}, timeout=300).json()
    by_q = {(it.get('searchQuery') or {}).get('term', ''): it for it in items}
    out = []
    for q, r in todo:
        it = by_q.get(q)
        site = ''
        for o in (it or {}).get('organicResults', []):
            host = urlparse(o.get('url') or '').netloc.lower()
            bare = host.replace('-', '').replace('.', '')
            if host and not any(s in host for s in SKIP) and                     any(t in bare for t in tokens(clean_name(r['name']))):
                site = 'https://' + host
                break
        out.append({'platform': r['platform'], 'name': clean_name(r['name']), 'city': city_of(r),
                    'storefront': r['url'], 'website': site})
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print('%d with a website of %d -> %s' % (sum(1 for o in out if o['website']), len(out), OUT))


if __name__ == '__main__':
    main()
