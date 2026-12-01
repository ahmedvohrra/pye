"""Find local multi-unit restaurant brands on Google Maps (Ahmed, 2026-11-26).

Step 1 of a 2-step Apify test: Google Maps search for our best cuisines in a
few mid-size metros, then keep websites that show up at 2+ places in the
results (a local chain), drop national chains and anything we already hold or
have searched. Writes the new domains for apify_leads_finder.py.

Price read live 2026-11-26: compass~crawler-google-places, $0.003 per place
(BRONZE). No contact or review add-ons, so no extra events. No phones kept.

  python pipeline/maps_chain_finder.py --cap 2.0
"""
import argparse
import collections
import csv
import json
import os
import re
import time
from urllib.parse import urlparse

import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ACTOR = 'compass~crawler-google-places'
CUISINES = ['coffee shop', 'donut shop', 'pizza restaurant', 'mediterranean restaurant',
            'chicken wings restaurant']
CITIES = ['Columbus, OH', 'Charlotte, NC', 'Nashville, TN', 'Kansas City, MO']
NATIONAL = re.compile(r'starbucks|dunkin|krispy|tim horton|dutch bros|peet|caribou|scooter|'
                      r'domino|pizza ?hut|papa ?john|little ?caesar|marco|hungry howie|jet\'?s|'
                      r'cava|zaxby|wingstop|buffalo wild|popeye|kfc|chick-fil|raising cane|'
                      r'mcdonald|wendy|subway|jimmy john|panera|chipotle|7brew|7 brew|biggby|'
                      r'shipley|duck donuts|tropical smoothie|first watch|crumbl|sonic|taco bell|'
                      r'mod ?pizza|blaze|jersey mike|firehouse|potbelly|mcalister|qdoba|moe', re.I)


def token():
    return next(l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env'), encoding='utf-8')
                if l.startswith('APIFY_TOKEN='))


def host(u):
    u = u or ''
    return urlparse(u if '//' in u else 'http://' + u).netloc.lower().replace('www.', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cap', type=float, default=2.0)
    ap.add_argument('--per', type=int, default=30, help='places per search')
    a = ap.parse_args()
    h = {'Authorization': 'Bearer ' + token()}
    searches = ['%s in %s' % (c, city) for c in CUISINES for city in CITIES]
    r = requests.post('https://api.apify.com/v2/acts/%s/runs' % ACTOR, headers=h, timeout=60,
                      params={'maxTotalChargeUsd': a.cap},
                      json={'searchStringsArray': searches, 'maxCrawledPlacesPerSearch': a.per,
                            'language': 'en', 'skipClosedPlaces': True,
                            'scrapeContacts': False, 'maxReviews': 0, 'maxImages': 0}).json()
    if 'error' in r:
        raise SystemExit(r['error'])
    run = r['data']
    while True:
        time.sleep(15)
        s = requests.get('https://api.apify.com/v2/actor-runs/' + run['id'], headers=h, timeout=30).json()['data']
        if s['status'] not in ('READY', 'RUNNING'):
            break
    items = requests.get('https://api.apify.com/v2/datasets/%s/items' % s['defaultDatasetId'],
                         params={'clean': 1, 'limit': 5000}, headers=h, timeout=120).json()
    for x in items:
        for k in list(x):
            if 'phone' in k.lower():
                x.pop(k)
    json.dump(items, open(os.path.join(ROOT, 'build', 'maps_chains_raw_2026-11-26.json'), 'w'), indent=0)
    print('run %s, %d places, $%.3f' % (s['status'], len(items), s.get('usageTotalUsd') or 0))

    by = collections.defaultdict(list)
    for x in items:
        d = host(x.get('website'))
        if d and not any(b in d for b in ('facebook.', 'instagram.', 'toasttab.', 'square.site', 'linktr.ee')):
            by[d].append(x)
    held = set()
    for f in ('build/apify_domains_full.txt', 'build/apify_domains_all.txt', 'build/apify_domains_2026-11-25.txt'):
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            held |= {l.strip().lower() for l in open(p, encoding='utf-8')}
    for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig')):
        if r.get('domain'):
            held.add(r['domain'].lower())
    out = []
    for d, xs in by.items():
        name = xs[0].get('title') or ''
        if len(xs) < 2 or NATIONAL.search(name + ' ' + d) or d in held:
            continue
        out.append((d, name, len(xs), xs[0].get('categoryName') or ''))
    out.sort(key=lambda t: -t[2])
    with open(os.path.join(ROOT, 'build', 'maps_chain_domains_2026-11-26.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(d for d, *_ in out) + '\n')
    print('%d websites seen, %d local chains (2+ places), new to us' % (len(by), len(out)))
    for d, n, c, cat in out[:40]:
        print('  %-32s %-34s %d  %s' % (d, n[:34], c, cat))


if __name__ == '__main__':
    main()
