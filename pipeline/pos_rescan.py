"""Re-read every site we hold that has no POS vendor yet, properly this time.

A 200-site sample on 2026-09-27 measured why 1,834 of our sites show no vendor:

    reachable, no vendor anywhere       66.5%
    unreachable                         17.5%
    HOMEPAGE HIT WE MISSED BEFORE       10.0%
    found on /order, /menu, etc          6.0%

So a sixth of them do have a readable vendor and the first pass simply did not
see it. Two causes, both in how we read rather than in what they publish:

  timeout=5   harvest_metro gives a site five seconds. A restaurant on cheap
              shared hosting often needs more, and a slow site is not a site
              without a POS. At timeout=10/deadline=25 one in ten answered.

  homepage only
              pos_detect reads one page. Plenty of restaurants put the ordering
              link on /order or /menu and keep the homepage a photo carousel.

This reads the homepage and then, only if that found nothing, the handful of
paths where an ordering link actually lives.

Resumable: every site read is appended to data/locations/pos_rescan.csv,
including the ones that found nothing, so a killed run costs one site and a
re-run does not pay for the same fetches twice.

  python pos_rescan.py               every site in master with no vendor
  python pos_rescan.py --limit 300   a slice, to sanity-check first
"""
import argparse
import collections
import csv
import glob
import os
import sys
import concurrent.futures as cf
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402

OUT = os.path.join(ROOT, 'data', 'locations', 'pos_rescan.csv')
COLS = ['website', 'pos_vendor', 'pos_confidence', 'pos_evidence', 'pos_all',
        'found_on', 'outcome']

# Where an ordering link lives when it is not on the homepage, in the order the
# sample found them. Anything past /online-ordering paid for itself once in 200.
PATHS = ['/order', '/order-online', '/menu', '/online-ordering', '/ordering']


def host(u):
    if not u:
        return ''
    try:
        h = urlparse(u if '://' in u else 'http://' + u).netloc.lower()
    except ValueError:
        return ''
    return h[4:] if h.startswith('www.') else h


def targets():
    """Sites we hold a contact for, that no scan has produced a vendor for."""
    master = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'),
                                 encoding='utf-8-sig')):
        h = host(r.get('website'))
        if h and h not in master:
            master[h] = r['website']

    has_vendor = set()
    files = glob.glob(os.path.join(ROOT, 'data', 'raw', '*_pos.csv'))
    files += glob.glob(os.path.join(ROOT, 'data', 'locations', 'pos_extra*.csv'))
    files += [os.path.join(ROOT, 'data', 'locations', 'littrell_pos_verified.csv')]
    for fn in files:
        if not os.path.exists(fn):
            continue
        for r in csv.DictReader(open(fn, encoding='utf-8-sig')):
            if (r.get('pos_vendor') or '').strip():
                h = host(r.get('website'))
                if h:
                    has_vendor.add(h)

    done = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT, encoding='utf-8-sig')):
            h = host(r.get('website'))
            if h:
                done.add(h)

    return [(h, master[h]) for h in sorted(master)
            if h not in has_vendor and h not in done]


def read(site):
    """Homepage first, then the ordering paths. Stops at the first vendor."""
    home = P.fetch(site, timeout=10, deadline=25)
    if not home:
        return {'website': site, 'outcome': 'unreachable'}
    v, c, ev, allv = P.detect(home)
    if v:
        return {'website': site, 'pos_vendor': v, 'pos_confidence': c,
                'pos_evidence': ev, 'pos_all': allv, 'found_on': '/',
                'outcome': 'found'}
    base = site.rstrip('/')
    for p in PATHS:
        html = P.fetch(base + p, timeout=8, deadline=20)
        if not html:
            continue
        v, c, ev, allv = P.detect(html)
        if v:
            return {'website': site, 'pos_vendor': v, 'pos_confidence': c,
                    'pos_evidence': ev, 'pos_all': allv, 'found_on': p,
                    'outcome': 'found'}
    return {'website': site, 'outcome': 'reachable, no vendor'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=24)
    a = ap.parse_args()

    todo = targets()
    if a.limit:
        todo = todo[:a.limit]
    print('%d sites to re-read -> %s' % (len(todo), os.path.relpath(OUT, ROOT)),
          flush=True)
    if not todo:
        return

    new = not os.path.exists(OUT)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
    if new:
        w.writeheader()

    tally, vend, n = collections.Counter(), collections.Counter(), 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(read, url): h for h, url in todo}
        for f in cf.as_completed(futs):
            try:
                row = f.result()
            except Exception as e:
                row = {'website': futs[f], 'outcome': 'error: %s' % type(e).__name__}
            w.writerow(row)
            fh.flush()
            n += 1
            tally[row['outcome']] += 1
            if row.get('pos_vendor'):
                vend[row['pos_vendor']] += 1
            if n % 200 == 0:
                print('  %d/%d  %s' % (n, len(todo), dict(tally)), flush=True)
    fh.close()

    print('\n%d read' % n)
    for k, c in tally.most_common():
        print('  %-24s %5d  %5.1f%%' % (k, c, 100.0 * c / max(n, 1)))
    print('\nvendors found:')
    for k, c in vend.most_common():
        print('  %-22s %4d' % (k, c))
    S4 = {'SkyTab', 'Shift4', 'Harbortouch', 'POSitouch', 'Restaurant Manager',
          'Future POS'}
    print('\nShift4 family: %d   SpotOn: %d'
          % (sum(c for v, c in vend.items() if v in S4), vend.get('SpotOn', 0)))


if __name__ == '__main__':
    main()
