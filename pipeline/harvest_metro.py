"""Run the free half of the pipeline over one or more metros.

For each metro: read data/raw/<metro>_independents.csv, scrape an email off
each restaurant's own site, detect its POS from the same site, write
data/raw/<metro>_pos.csv, which is where build_master reads them from.

Both steps are free. Nothing here calls a paid API.

  python harvest_metro.py los_angeles san_francisco birmingham
  python harvest_metro.py --all
"""
import argparse
import csv
import os
import sys
import collections
import concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
# data/raw is where every harvest file lives and where build_master looks.
# This used to read and write data/ and the files were moved by hand
# afterwards, which is a step nobody remembers on the next metro.
DATA = os.path.abspath(os.path.join(HERE, '..', 'data', 'raw'))
sys.path.insert(0, HERE)

import provenance                      # noqa: E402
import restaurant_email as rm          # noqa: E402
from pos_detect import fetch, detect   # noqa: E402

# these lists are large, so keep per-site work short
_orig = rm.fetch
rm.fetch = lambda u, **kw: _orig(u, timeout=5, deadline=15)
rm.CONTACT_PATHS = rm.CONTACT_PATHS[:2]

METROS = ['los_angeles', 'san_francisco', 'san_diego', 'birmingham', 'san_jose',
          'oakland', 'fresno', 'sacramento', 'long_beach', 'las_vegas']


def one_row(r):
    site = r.get('website', '')
    if r.get('email'):
        r['rest_email'], r['rest_email_grade'] = r['email'], 'osm'
        # the OSM address keeps whatever provenance the source row carried
        r.update({'rest_' + k: v for k, v in provenance.carry(r).items()})
    else:
        try:
            found = rm.emails_on_site(site)
            e, g = rm.pick_best(found)
        except Exception:
            found, e, g = {}, '', 'err'
        r['rest_email'], r['rest_email_grade'] = e, g
        r.update(rm.provenance_of(found, e, prefix='rest_'))
    # detect() has returned four values since the 2026-09-12 rewrite, when
    # every match started carrying the string it matched on. This unpacked two
    # and would have raised on the first row of the next metro harvested.
    v, c, ev, allv = detect(fetch(site, timeout=5))
    r['pos_vendor'], r['pos_confidence'] = v, c
    r['pos_evidence'], r['pos_all'] = ev, allv
    return r


def run(metro, workers=32):
    src = os.path.join(DATA, metro + '_independents.csv')
    if not os.path.exists(src):
        print(f'{metro}: no source file, skipped', flush=True)
        return None
    rows = list(csv.DictReader(open(src, encoding='utf-8-sig')))
    out = []
    with cf.ThreadPoolExecutor(workers) as ex:
        for r in ex.map(one_row, rows):
            out.append(r)
    dst = os.path.join(DATA, metro + '_pos.csv')
    with open(dst, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    em = [x for x in out if x['rest_email']]
    hi = [x for x in out if x['pos_confidence'] == 'high']
    both = [x for x in out if x['rest_email'] and x['pos_confidence'] == 'high']
    print(f'{metro:16s} {len(out):5d} rows | {len(em):5d} emails ({len(em)/len(out):3.0%}) | '
          f'{len(hi):4d} POS | {len(both):4d} mailable+POS', flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('metros', nargs='*')
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    todo = METROS if (a.all or not a.metros) else a.metros

    grand = collections.Counter()
    for m in todo:
        out = run(m)
        if out:
            grand['rows'] += len(out)
            grand['emails'] += sum(1 for x in out if x['rest_email'])
            grand['pos'] += sum(1 for x in out if x['pos_confidence'] == 'high')
            grand['both'] += sum(1 for x in out if x['rest_email']
                                 and x['pos_confidence'] == 'high')
    print(f'\nTOTAL {grand["rows"]} rows, {grand["emails"]} emails, '
          f'{grand["pos"]} POS identified, {grand["both"]} mailable with a POS')


if __name__ == '__main__':
    main()
