"""Turn a restaurant name from an ordering page into its own website.

pos_directory.py finds restaurants by the POS they run, but an ordering page
gives only a name: "Grove Tavern", "Pure Poke", "Timbers Roadhouse". The page
itself is a JavaScript app and a plain fetch of it returns zero bytes, so the
address, phone and website cannot be read off it. This is the missing step.

THE DANGER, AND WHAT STOPS IT

"Grove Tavern" has namesakes in a dozen states. Searching the name and taking
the first restaurant-looking result would, often enough, hand us a different
business entirely, and we would then email them a sentence asserting which
POS they run. Wrong, and obviously wrong to the reader.

So a candidate site is accepted only when it carries the SAME POS marker that
found the restaurant in the first place. A site claiming to be Grove Tavern
that does not link to order.spoton.com is not the Grove Tavern we found. The
marker is the proof, the name is only the lead, and the matched evidence is
written onto the row so the decision can be re-read later.

That makes a miss cheap and a false match nearly impossible: the failure mode
is "no website found", not "wrong restaurant emailed".

Costs 1 Serper credit per restaurant searched, plus a page fetch per
candidate. Resumable: finished names are skipped on a restart.

  python name_to_site.py --dry-run     show what it would search
  python name_to_site.py --limit 20    a sample
  python name_to_site.py               everything with a name
"""
import argparse
import collections
import csv
import io
import os
import re
import sys
import time
from urllib.parse import urlparse

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402

SRC = os.path.join(ROOT, 'data', 'locations',
                   'pos_directory_candidates.csv')
OUT = os.path.join(ROOT, 'data', 'locations', 'pos_directory_sites.csv')

# The marker that must reappear on the candidate's own site for us to
# believe it is the same business. Keyed by the pos_hint already on the row.
PROOF = {
    'SpotOn':  re.compile(r'order\.spoton\.com|spoton\.com', re.I),
    'SkyTab':  re.compile(r'online\.skytab\.com|skytab\.online|skytab\.com',
                          re.I),
    'Shift4':  re.compile(r'shift4\.com|skytab', re.I),
}

# Never a restaurant's own site.
SKIP = re.compile(
    r'(^|\.)(google|bing|duckduckgo|yelp|facebook|instagram|twitter|x|'
    r'tiktok|youtube|linkedin|tripadvisor|doordash|ubereats|grubhub|'
    r'postmates|seamless|opentable|resy|wikipedia|reddit|pinterest|'
    r'apple|yellowpages|mapquest|zomato|allmenus|menupix|restaurantji|'
    r'tripadvisor|foursquare|nextdoor|groupon|eventbrite|indeed|'
    r'ziprecruiter|glassdoor|spoton|skytab|shift4|toasttab|'
    # snapchat.com/place/mr-tea-n-bites matched on the first run: these
    # carry a business page that can mention the POS without being the
    # restaurant's own site.
    r'snapchat|threads|bsky|mastodon|yellowpage|citysearch|chamberofcommerce|'
    r'loopnet|crexi|bizbuysell|manta|dnb|bbb)\.', re.I)


def host_of(u):
    try:
        h = (urlparse(u).hostname or '').lower()
    except Exception:
        return ''
    return h[4:] if h.startswith('www.') else h


def serper(q, key, num=10, tries=4):
    """Retries the network, not the API's answer.

    The first run of this died at row 53 of 387 on a one-off DNS failure
    (getaddrinfo), losing nothing because the file is written as it goes, but
    stopping for an hour for no reason. A refused or rate-limited request is
    a real answer and comes straight back; only a dropped connection is
    worth trying again.
    """
    last = ''
    for i in range(tries):
        try:
            r = requests.post('https://google.serper.dev/search',
                              headers={'X-API-KEY': key,
                                       'Content-Type': 'application/json'},
                              json={'q': q, 'num': num}, timeout=45)
        except requests.exceptions.RequestException as e:
            last = type(e).__name__
            time.sleep(min(20, 3 * (i + 1)))
            continue
        if r.status_code >= 300:
            return [], 'http %s' % r.status_code
        j = r.json() or {}
        if j.get('message'):
            return [], str(j['message'])[:60]
        return [(it.get('link', ''), it.get('title', ''))
                for it in (j.get('organic') or [])], ''
    return [], 'network: %s' % last


def confirm(url, vendor):
    """Fetch a candidate and look for the POS marker. Returns the matched
    evidence, or '' when the site does not prove itself."""
    pat = PROOF.get(vendor)
    if not pat:
        return ''
    try:
        html = P.fetch(url, timeout=12, deadline=35)
    except Exception:
        return ''
    if not html:
        return ''
    m = pat.search(html)
    if not m:
        return ''
    i = max(0, m.start() - 60)
    return html[i:m.end() + 60].replace('\n', ' ')[:160]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--candidates', type=int, default=4,
                    help='how many search results to try per restaurant')
    a = ap.parse_args()

    if not os.path.exists(SRC):
        sys.exit('no %s - run pos_directory.py first' % SRC)
    rows = [r for r in csv.DictReader(io.open(SRC, encoding='utf-8-sig'))
            if r.get('kind') == 'ordering-page'
            and (r.get('restaurant') or '').strip()
            and (r.get('pos_hint') or '').strip()]

    done = set()
    if os.path.exists(OUT):
        done = {r['restaurant'] for r in
                csv.DictReader(io.open(OUT, encoding='utf-8-sig'))}
    todo = [r for r in rows if r['restaurant'] not in done]
    if a.limit:
        todo = todo[:a.limit]

    print('%d named restaurants on file, %d already resolved, %d to do'
          % (len(rows), len(done), len(todo)))
    print('cost: 1 Serper credit each, about %d' % len(todo))

    if a.dry_run:
        for r in todo[:10]:
            print('   %-44s %s' % (r['restaurant'][:44], r['pos_hint']))
        return
    if not todo:
        return

    key = os.environ.get('SERPER_API_KEY', '').strip()
    if not key:
        sys.exit('SERPER_API_KEY not set')

    new = not os.path.exists(OUT)
    fh = io.open(OUT, 'a', encoding='utf-8', newline='')
    cols = ['restaurant', 'pos_hint', 'website', 'proof', 'tried',
            'ordering_url']
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
    if new:
        w.writeheader()

    tally = collections.Counter()
    for i, r in enumerate(todo, 1):
        name, vendor = r['restaurant'], r['pos_hint']
        results, err = serper('%s restaurant' % name, key)
        if err:
            tally['search failed'] += 1
            print('   search failed for %s: %s' % (name[:30], err))
            time.sleep(0.4)
            continue
        cands = []
        for url, title in results:
            h = host_of(url)
            if not h or SKIP.search(h) or h in cands:
                continue
            cands.append(url)
            if len(cands) >= a.candidates:
                break
        site, proof = '', ''
        for url in cands:
            ev = confirm(url, vendor)
            if ev:
                site, proof = url, ev
                break
        tally['matched' if site else 'no site proved itself'] += 1
        w.writerow({'restaurant': name, 'pos_hint': vendor, 'website': site,
                    'proof': proof, 'tried': len(cands),
                    'ordering_url': r.get('url', '')})
        fh.flush()
        if i % 10 == 0:
            print('   %d/%d, %d matched' % (i, len(todo), tally['matched']),
                  flush=True)
        time.sleep(0.4)
    fh.close()

    print()
    for k, n in tally.most_common():
        print('   %-26s %4d' % (k, n))
    print()
    print('wrote %s' % OUT)
    print('a matched row carries the evidence string that proved it, so the '
          'match can be re-read rather than trusted.')


if __name__ == '__main__':
    main()
