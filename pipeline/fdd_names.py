"""Extract franchisee NAMES from a brand's Item 20, for brands that print names
but not emails (the Jersey Mike's / Wingstop shape -- the common case).

Output feeds a person-database enricher (FullEnrich / BetterContact), which is
the only paid step in the pipeline. Test on 50 free credits before buying.

  python fdd_names.py "Wing-Stop" -o wingstop_names.csv
"""
import argparse
import csv
import os
import re
import sys
import tempfile

import cards_lib
import screener


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('brand')
    ap.add_argument('-o', '--out', default=None)
    a = ap.parse_args()

    recs = [r for r in cards_lib.search(franchiseName=a.brand) if r['url']]
    if not recs:
        sys.exit('no Clean FDD found for {!r}'.format(a.brand))
    recs.sort(key=lambda r: (r['year'], r['doc']), reverse=True)
    rec = recs[0]
    brand = re.sub(r'\s+', ' ', rec['brand']).strip()
    print('using: {} | {} | {}'.format(brand[:60], rec['year'], rec['doc']))

    fd, path = tempfile.mkstemp(suffix='.pdf')
    os.close(fd)
    try:
        s = cards_lib.new_session()
        with s.get(rec['url'], timeout=600, stream=True) as r:
            with open(path, 'wb') as f:
                for c in r.iter_content(1 << 16):
                    f.write(c)
        res = screener.screen_pdf(path)
    finally:
        if os.path.exists(path):
            os.remove(path)

    out = a.out or re.sub(r'[^A-Za-z0-9]+', '_', a.brand).strip('_').lower() + '_names.csv'
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['first_name', 'last_name', 'full_name', 'brand'])
        for p in res['people']:
            b = p.split()
            w.writerow([b[0], b[-1], p, brand])

    print('\n{} names, {} emails -> {}'.format(
        len(res['people']), res['unique_emails'], out))
    if res['unique_emails'] >= 5:
        print('note: this brand also prints emails. Run fdd_extract.py + '
              'build_leads.py first -- those are free and need no enrichment.')
    if not res['people']:
        print('note: no names in Item 20. This brand is entity-only; skip it.')


if __name__ == '__main__':
    main()
