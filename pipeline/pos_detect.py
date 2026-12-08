r"""Detect a restaurant's POS / online-ordering vendor from its own website.

The signal is the online-ordering link. A restaurant almost never names its POS,
but the "Order Online" button points at the vendor that runs it, and that URL is
public on the homepage.

This is what powers sequence E. It is also the only sequence signal we can get
for free, with no API and no per-row cost.

Read the result honestly: this detects the ORDERING vendor, which is usually but
not always the POS. Toast online ordering means Toast POS. A ChowNow link means
a third-party ordering layer that could sit on anything, so those are marked
lower confidence and should not be used to claim we know their POS.

Every pattern must be anchored to a real vendor hostname. The first version of
this file was not, and it cost us 137 wrong rows:

  'Olo'      matched `\.olo\.`, which hit Wix's own feature flags --
             `specs.restaurants.OLO.livesite`. Every Wix restaurant site with
             online ordering was filed as an Olo customer. Olo sells to brands
             at Shake Shack scale; the rows it produced were single-site Chicago
             cafes, which should have been the tell.
  'BentoBox' matched the bare word `bentobox`, so a Japanese menu listing a
             bento box lunch would have qualified.
  'Slice'    matched `slice.com`, which is not Slice's ordering domain.

So: `pos_evidence` now carries the exact string that matched. A detection you
cannot see the evidence for is a detection you cannot trust.

  python pos_detect.py in.csv -o out.csv --col website
"""
import argparse
import csv
import re
import collections
import time
import concurrent.futures as cf

import requests
import socket
import urllib3.util.connection
urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET   # IPv6 is broken here, see restaurant_email.py
import urllib3

urllib3.disable_warnings()

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36')

# high confidence: the vendor runs the POS, not just a marketing site
POS = [
    ('Toast',       r'toasttab\.com|toast-?tab', 'high'),
    ('Square',      r'square\.site|squareup\.com|squarecdn\.com', 'high'),
    ('Clover',      r'\bclover\.com|order\.clover|\bclover\.net', 'high'),
    # olo.shift4.com: the Shift4 Dine ordering host after the 2026-05-12
    # rename, seen behind a per-restaurant migration flag on 2026-11-04
    ('SkyTab',      r'skytab\.online|skytab\.com|olo\.shift4\.com', 'high'),
    # the rest of the Shift4 family. Jegil accepts single-location restaurants
    # only on Shift4 or SpotOn, so every one of these is worth finding.
    ('Harbortouch', r'\bharbortouch\.com', 'high'),
    ('POSitouch',   r'\bpositouch\.com', 'high'),
    ('Restaurant Manager', r'\brestaurantmanager\.net|\brmpos\.com', 'high'),
    ('Future POS',  r'\bfuturepos\.com', 'high'),
    ('Shift4',      r'\bshift4\.com|\bshift4shop\.com', 'high'),
    ('Union',       r'getunion\.com', 'high'),
    ('SpotOn',      r'\bspoton\.com|spotonorder', 'high'),
    ('TouchBistro', r'touchbistro\.com', 'high'),
    ('Revel',       r'revelsystems\.com', 'high'),
    # mylightspeed.app is Lightspeed's ordering domain and was invisible to
    # us: found by unknown_vendors.py on 2026-10-19, on 21 of 284 sampled
    # sites that had a website and no trigger at all. Same vendor we already
    # accept, second domain. Added after reading the real links, not guessed.
    ('Lightspeed',  r'lightspeedhq\.com|mylightspeed\.app', 'high'),
    ('Heartland',   r'heartlandpaymentsystems|heartland\.us', 'high'),
    # Found 2026-09-16 by sampling sites that produced no trigger at all
    # (unknown_vendors.py). Each pattern is anchored on the vendor's own
    # ordering host, and the matched link is stored as evidence.
    #
    # spotapps.co is SpotHopper, a restaurant marketing and website platform,
    # NOT SpotOn. It was first labelled SpotOn from the domain name alone and
    # made 62 rows look like single-location SpotOn customers; the evidence
    # showed spothopperapp.com beside it. It is a site builder, so it never
    # creates a POS trigger ('site' confidence).
    ('SpotHopper',  r'spotapps\.co|spothopperapp\.com', 'site'),
    ('HungerRush',  r'hungerrush\.com', 'high'),
    ('Paytronix',   r'order\.myguestaccount\.com', 'low'),
    ('Incentivio',  r'incentivio\.com', 'low'),
    ('Open Dining', r'opendining\.net', 'low'),
    ('WebOrder',    r'weborder\.net', 'low'),
    ('OrderExperience', r'orderexperience\.net', 'low'),
    # ordering layers: real signal, but the POS underneath is unknown
    ('Olo',         r'\bolo\.com', 'low'),
    ('ChowNow',     r'\bchownow\.com', 'low'),
    ('Slice',       r'\bslicelife\.com', 'low'),
    ('MenuFy',      r'\bmenufy\.com', 'low'),
    ('BentoBox',    r'\bgetbento\.com|powered by bentobox', 'low'),
    ('Popmenu',     r'\bpopmenu\.com', 'low'),
    ('DoorDash',    r'\border\.online|doordash\.com/store', 'low'),
    ('UberEats',    r'ubereats\.com/store', 'low'),
    ('Grubhub',     r'grubhub\.com/restaurant', 'low'),
    # not a POS at all, but worth knowing: a Wix site using Wix's own ordering
    # is a restaurant running the lightest setup there is. Wix calls the feature
    # OLO internally, which is what the old Olo pattern was really matching.
    ('Wix ordering', r'specs\.restaurants\.OLO|restaurants\.mobile\.olo', 'site'),
]
COMPILED = [(n, re.compile(p, re.I), c) for n, p, c in POS]


def fetch(url, timeout=8, deadline=25, cap=400000):
    """Fetch a page, and actually give up when it says it will.

    requests' `timeout` is per socket read, not a total. A server that dribbles
    one byte every seven seconds satisfies it forever, and a single site like
    that stalled a whole city's scan for half an hour. So the body is streamed
    against a wall clock and a byte cap: we only ever look at the first 400KB
    anyway, and nothing past that has ever carried an ordering link.
    """
    if not url:
        return ''
    if not url.startswith('http'):
        url = 'https://' + url
    started = time.time()
    try:
        r = requests.get(url, headers={'User-Agent': UA}, timeout=timeout,
                         verify=False, allow_redirects=True, stream=True)
        if r.status_code >= 400:
            return ''
        chunks, total = [], 0
        for chunk in r.iter_content(16384):
            chunks.append(chunk)
            total += len(chunk)
            if total >= cap or time.time() - started > deadline:
                break
        return b''.join(chunks).decode(r.encoding or 'utf-8', 'ignore')
    except Exception:
        return ''
    finally:
        try:
            r.close()
        except Exception:
            pass


def detect(html):
    """Return (vendor, confidence, evidence, every vendor found).

    The single `vendor` is the one worth writing copy about. `pos_all` keeps the
    rest, because a restaurant on both ChowNow and DoorDash is a different
    prospect from one on ChowNow alone, and the old one-vendor-per-site answer
    could not tell those apart.
    """
    if not html:
        return '', '', '', ''
    hits = []
    for n, rx, c in COMPILED:
        m = rx.search(html)
        if m:
            # keep a little of the surrounding text: the match alone does not
            # show whether it came from a link or from a Wix config blob
            lo = max(0, m.start() - 40)
            ctx = ' '.join(html[lo:m.end() + 20].split())
            hits.append((n, c, ' '.join(ctx.split())))
    if not hits:
        return '', '', '', ''
    allv = '|'.join(h[0] for h in hits)
    pick = hits[0]
    for h in hits:
        if h[1] == 'high':        # a real POS beats an ordering layer
            pick = h
            break
    else:
        for h in hits:
            if h[1] == 'low':     # an ordering layer beats a site builder
                pick = h
                break
    return pick[0], pick[1], pick[2], allv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='pos_detected.csv')
    ap.add_argument('--col', default='website')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=20)
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    if a.limit:
        rows = rows[:a.limit]

    def work(r):
        v, c, ev, allv = detect(fetch(r.get(a.col, '')))
        r['pos_vendor'], r['pos_confidence'] = v, c
        r['pos_evidence'], r['pos_all'] = ev, allv
        return r

    out = []
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for i, r in enumerate(ex.map(work, rows), 1):
            out.append(r)
            if i % 250 == 0:
                found = sum(1 for x in out if x['pos_vendor'])
                print(f'  {i}/{len(rows)}  detected {found}', flush=True)

    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    found = [x for x in out if x['pos_vendor']]
    print(f'\n{len(out)} sites, POS detected on {len(found)} '
          f'({len(found) / max(1, len(out)):.0%})')
    hi = [x for x in found if x['pos_confidence'] == 'high']
    print(f'  high confidence (vendor runs the POS): {len(hi)}')
    for v, n in collections.Counter(x['pos_vendor'] for x in found).most_common():
        conf = next(c for name, _, c in POS if name == v)
        print(f'   {v:12s} {n:5d}  {conf}')
    print(f'\n-> {a.out}')


if __name__ == '__main__':
    main()
