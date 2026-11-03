"""Run our own POS detection over an Apollo company export.

Apollo sells companies, not signals. A row arrives with a name, a domain, an
employee band and an industry tag, and none of that is a reason to email
anyone. Sequences D, E, E2, G and H each open on something we read off the
restaurant's own site, so an Apollo row cannot enter the list until that site
has been read the same way every other row was.

That is the whole point of exporting companies rather than contacts: the
domain is free, the detector is free, and an email costs a credit. Reading the
sites first means credits are only ever spent on businesses that already
passed.

Apollo does hand over one thing worth having: "Number of Retail Locations",
which is Jegil's 3+ rule stated by the data provider. It is recorded here next
to what the site says, so the two can disagree in the open rather than one
quietly overwriting the other.

  python apollo_detect.py ~/Downloads/apollo-accounts-export.csv
  python apollo_detect.py <file> --limit 25
"""
import argparse
import collections
import csv
import os
import sys
import concurrent.futures as cf
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402

COLS = ['company', 'website', 'domain', 'city', 'state', 'employees',
        'apollo_locations', 'pos_vendor', 'pos_confidence', 'pos_evidence',
        'phone', 'outcome']


def host(u):
    if not u:
        return ''
    try:
        h = urlparse(u if '://' in u else 'http://' + u).netloc.lower()
    except ValueError:
        return ''
    return h[4:] if h.startswith('www.') else h


def read(row):
    site = (row.get('Website') or '').strip()
    out = {
        'company': row.get('Company Name', ''),
        'website': site,
        'domain': host(site),
        'city': row.get('Company City', ''),
        'state': row.get('Company State', ''),
        'employees': row.get('# Employees', ''),
        'apollo_locations': row.get('Number of Retail Locations', ''),
        'phone': row.get('Company Phone', ''),
    }
    if not site:
        out['outcome'] = 'no website'
        return out
    html = P.fetch(site, timeout=12, deadline=28)
    if not html:
        out['outcome'] = 'unreachable'
        return out
    # detect() returns four values since the 2026-09-12 rewrite: the vendor,
    # the confidence, the exact string matched, and every vendor seen.
    vendor, conf, ev, _all = P.detect(html)
    if vendor:
        out.update({'pos_vendor': vendor, 'pos_confidence': conf,
                    'pos_evidence': (ev or '')[:200], 'outcome': 'pos found'})
    else:
        out['outcome'] = 'reachable, no POS on the page'
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out',
                    default=os.path.join(ROOT, 'data', 'apollo_detect.csv'))
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=16)
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    if a.limit:
        rows = rows[:a.limit]
    print('%d companies from %s' % (len(rows), os.path.basename(a.infile)),
          flush=True)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    fh = open(a.out, 'w', newline='', encoding='utf-8-sig')
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
    w.writeheader()

    tally, vendors, n = collections.Counter(), collections.Counter(), 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for out in ex.map(read, rows):
            w.writerow(out)
            fh.flush()
            n += 1
            tally[out['outcome']] += 1
            if out.get('pos_vendor'):
                vendors[out['pos_vendor']] += 1
            if n % 50 == 0:
                print('  %d/%d  %s' % (n, len(rows), dict(tally)), flush=True)
    fh.close()

    print('\n%d read -> %s' % (n, a.out))
    for k, c in tally.most_common():
        print('  %-32s %4d  %5.1f%%' % (k, c, 100.0 * c / max(n, 1)))
    if vendors:
        print('\nvendors found:')
        for k, c in vendors.most_common(12):
            print('  %-22s %4d' % (k, c))

    # What would actually survive Jegil's rule, counted the same way the live
    # pipeline counts it: 3+ locations on any POS, or Shift4/SpotOn at any size.
    SHIFT4 = ('SkyTab', 'Shift4', 'Harbortouch', 'POSitouch', 'Restaurant Manager',
              'Future POS')
    keep = 0
    for r in csv.DictReader(open(a.out, encoding='utf-8-sig')):
        try:
            loc = int(float(r['apollo_locations'] or 0))
        except ValueError:
            loc = 0
        v = r.get('pos_vendor') or ''
        if loc >= 3 or v in SHIFT4 or v == 'SpotOn':
            keep += 1
    print('\n%d of %d would pass the 3+ / Shift4 / SpotOn rule' % (keep, n))


if __name__ == '__main__':
    main()
