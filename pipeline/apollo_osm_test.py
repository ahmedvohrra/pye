"""A 25-row Apollo test for the OSM operators that publish no address.

1,073 operators load their site, run 3 to 15 stores and carry a readable
POS, and none of them publishes an email anywhere. A sample of 25 read on
2026-11-02 found no Cloudflare protection and no obfuscation: 92% simply
have a contact form and nothing else, so no amount of better scraping
reaches them. A person database is the only route left.

The last person-database attempt measured a 5% hit rate with 55% wrong
company, and that number does not transfer here. It was taken on FDD rows
where the domain itself was a guess built from a legal entity name, and the
wrong-company rate was the guess failing, not the provider. Here OSM proved
the domain by finding 3 to 15 physical stores that list it. So the hit rate
has to be measured again rather than assumed, in either direction, and 25
rows is enough to tell a good channel from a dead one before spending 1,073
credits.

Same columns as apollo_import.py so the upload is identical. Nothing is
bought here: this writes the file for Ahmed to upload himself.

  python apollo_osm_test.py [-n 25]
"""
import argparse
import csv
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'data', 'locations',
                   'osm_new_operators_enriched.csv')
OUT = os.path.join(ROOT, 'build', 'apollo_osm_test.csv')
COLS = ['company', 'website', 'domain', 'city', 'state',
        'what we know', 'email we hold now']


def host(u):
    h = re.sub(r'^https?://', '', u or '').split('/')[0].lower()
    return h[4:] if h.startswith('www.') else h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-n', type=int, default=25)
    a = ap.parse_args()

    rows = list(csv.DictReader(io.open(SRC, encoding='utf-8')))
    pool = [r for r in rows
            if not (r.get('email') or '').strip()
            and r.get('site_loaded') == 'yes']
    print('%d operators load a site and publish no address' % len(pool))

    # spend the test on the rows a name is worth most on: a POS we read off
    # their own page means the email can name it, and more stores means a
    # bigger operator. A test run on the weakest rows measures nothing.
    def rank(r):
        try:
            units = int(r.get('units_osm') or 0)
        except ValueError:
            units = 0
        return (0 if (r.get('pos_confidence') or '') == 'high' else
                1 if r.get('pos_vendor') else 2, -units)

    pick = sorted(pool, key=rank)[:a.n]

    with io.open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in pick:
            st = (r.get('states') or '').split()
            w.writerow({
                'company': r.get('name'),
                'website': r.get('website'),
                'domain': host(r.get('website')),
                'city': '',
                'state': st[0].split(':')[0] if st else '',
                'what we know': '%s stores, POS %s (%s)'
                                % (r.get('units_osm'),
                                   r.get('pos_vendor') or 'unknown',
                                   r.get('pos_confidence') or '-'),
                'email we hold now': '',
            })

    print('%d rows -> %s' % (len(pick), OUT))
    print()
    print('%-28s %-30s %-4s %s' % ('company', 'domain', 'un', 'POS'))
    for r in pick:
        print('%-28s %-30s %-4s %s (%s)'
              % ((r.get('name') or '')[:28], host(r.get('website'))[:30],
                 r.get('units_osm'), r.get('pos_vendor') or 'unknown',
                 r.get('pos_confidence') or '-'))


if __name__ == '__main__':
    main()
