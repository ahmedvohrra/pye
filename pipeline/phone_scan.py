"""Read a restaurant's phone number off their own website.

Jegil is in the US and can pick up a phone; Ahmed is in Pakistan and cannot.
So the list being email-only is a limit on us, not on him, and a number on the
row is the cheapest thing we can hand him.

We hold a phone on 364 of 1,432 send-ready rows. The gap is almost all
osm_discovery, which is 477 rows at zero percent: OpenStreetMap carries a phone
tag but our state extracts never kept the column, and re-cutting the nationwide
file to recover it costs more than reading the sites.

So this reads the site, the same way pos_detect does, and takes the number from
there. Two ways, and which one answered is recorded:

  tel       an <a href="tel:..."> link. Unambiguous, the site is telling us.
  text      a US number written out in the page text, strictly formatted.

The text pass only accepts (555) 555-5555, 555-555-5555 and 555.555.5555, and
drops anything whose area code cannot exist. Loose digit matching pulls in
prices, dates and order numbers, and a wrong phone number handed to a client to
dial is worse than a blank cell.

Every number found on the site is kept in `all_phones`, because a multi-location
operator has one per store and the reader may want the one near them.

Resumable: every site is appended as it finishes, including the ones that found
nothing, so a killed run costs one site.

  python phone_scan.py                 every send-ready row with no phone
  python phone_scan.py --limit 25      a slice, to sanity-check first
  python phone_scan.py --all           every send-ready row, even if we have one
"""
import argparse
import collections
import csv
import os
import re
import sys
import concurrent.futures as cf
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402
from sendable import sendable                                # noqa: E402

OUT = os.path.join(ROOT, 'data', 'locations', 'site_phones.csv')
COLS = ['website', 'phone', 'method', 'all_phones', 'outcome']

PATHS = ['/contact', '/contact-us', '/locations', '/about', '/find-us']

TEL = re.compile(r'href\s*=\s*["\']tel:([^"\']{7,25})["\']', re.I)
# strictly formatted only. A bare \d{10} would match prices, dates and ids.
TEXT = re.compile(r'\(?([2-9]\d{2})\)?[\s.-]([2-9]\d{2})[\s.-](\d{4})\b')

# N11 codes are service numbers, not businesses
BAD_AREA = {'411', '611', '711', '811', '911', '555', '000'}


def clean(raw):
    """-> 10 digits, or '' if it is not a dialable US number."""
    d = re.sub(r'\D', '', raw or '')
    if len(d) == 11 and d.startswith('1'):
        d = d[1:]
    if len(d) != 10:
        return ''
    if d[:3] in BAD_AREA or d[0] in '01' or d[3] in '01':
        return ''
    if len(set(d)) <= 2:                       # 8888888888 and friends
        return ''
    return d


def fmt(d):
    return '(%s) %s-%s' % (d[:3], d[3:6], d[6:])


def host(u):
    if not u:
        return ''
    try:
        h = urlparse(u if '://' in u else 'http://' + u).netloc.lower()
    except ValueError:
        return ''
    return h[4:] if h.startswith('www.') else h


def pick(found):
    """The number the site repeats most. Ties keep the order it was seen in."""
    order = {t: i for i, t in enumerate(reversed(found))}
    best = max(set(found), key=lambda t: (found.count(t), order[t]))
    uniq = list(dict.fromkeys(found))
    return best, uniq


def read(site):
    base = site.rstrip('/')
    home = P.fetch(site, timeout=12, deadline=28)
    if not home:
        return {'website': site, 'outcome': 'unreachable'}

    pages = [home]
    tels = [t for t in (clean(m.group(1)) for m in TEL.finditer(home)) if t]

    # only pay for more pages when the homepage did not answer
    if not tels:
        for p in PATHS:
            h = P.fetch(base + p, timeout=9, deadline=20)
            if h:
                pages.append(h)
                tels += [t for t in (clean(m.group(1)) for m in TEL.finditer(h)) if t]
                if tels:
                    break

    if tels:
        best, uniq = pick(tels)
        return {'website': site, 'phone': fmt(best), 'method': 'tel',
                'all_phones': ' | '.join(fmt(t) for t in uniq[:12]),
                'outcome': 'found'}

    found = []
    for html in pages:
        txt = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', html,
                     flags=re.S | re.I)
        txt = re.sub(r'<[^>]+>', ' ', txt)
        for m in TEXT.finditer(txt):
            d = clean(''.join(m.groups()))
            if d:
                found.append(d)
    if found:
        best, uniq = pick(found)
        return {'website': site, 'phone': fmt(best), 'method': 'text',
                'all_phones': ' | '.join(fmt(t) for t in uniq[:12]),
                'outcome': 'found'}

    return {'website': site, 'outcome': 'reachable, no number on the page'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--all', action='store_true',
                    help='read every send-ready site, not just those with no phone')
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r) and r.get('website')]
    want = rows if a.all else [r for r in rows if not (r.get('phone') or '').strip()]

    done = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT, encoding='utf-8-sig')):
            done.add(host(r.get('website')))

    todo, seen = [], set()
    for r in want:
        h = host(r['website'])
        if h and h not in done and h not in seen:
            seen.add(h)
            todo.append(r['website'])
    if a.limit:
        todo = todo[:a.limit]

    print('%d send-ready, %d need a phone, %d distinct sites to read (%d done)'
          % (len(rows), len(want), len(todo), len(done)), flush=True)
    if not todo:
        return

    new = not os.path.exists(OUT)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
    if new:
        w.writeheader()

    tally, meth, n = collections.Counter(), collections.Counter(), 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(read, s): s for s in todo}
        for f in cf.as_completed(futs):
            try:
                row = f.result()
            except Exception as e:
                row = {'website': futs[f],
                       'outcome': 'error: %s' % type(e).__name__}
            w.writerow(row)
            fh.flush()
            n += 1
            tally[row['outcome']] += 1
            if row.get('method'):
                meth[row['method']] += 1
            if n % 50 == 0:
                print('  %d/%d  %s' % (n, len(todo), dict(tally)), flush=True)
    fh.close()

    print('\n%d sites read' % n)
    for k, c in tally.most_common():
        print('  %-36s %5d  %5.1f%%' % (k, c, 100.0 * c / max(n, 1)))
    if meth:
        print('\nhow the number was found:')
        for k, c in meth.most_common():
            print('  %-10s %5d' % (k, c))


if __name__ == '__main__':
    main()
