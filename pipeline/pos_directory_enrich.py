"""Pull an address off the websites that name_to_site.py verified.

The POS is already settled for these rows: a site only got matched because it
carried the same ordering-domain marker the restaurant was found by. So this
is not looking for a vendor, it is looking for a way to write to them, and it
re-reads the POS only to store the evidence on the row the way every other
source does.

Every one of these is on SpotOn, SkyTab or Shift4, which Jegil accepts at any
size, so no location count is needed and none is attempted.

Free. Fetches public pages and calls no paid API. Resumable.

  python pos_directory_enrich.py            report what it would do
  python pos_directory_enrich.py --run
"""
import argparse
import collections
import concurrent.futures as cf
import csv
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402
import restaurant_email as RE                                # noqa: E402

SRC = os.path.join(ROOT, 'data', 'locations', 'pos_directory_sites.csv')
OUT = os.path.join(ROOT, 'data', 'locations', 'pos_directory_enriched.csv')
COLS = ['restaurant', 'pos_hint', 'website', 'email', 'email_grade',
        'pos_vendor', 'pos_confidence', 'pos_evidence', 'site_loaded']


def work(r):
    site = r['website']
    try:
        html = P.fetch(site, timeout=14, deadline=40)
        vendor, conf, ev, _ = P.detect(html)
    except Exception:
        html, vendor, conf, ev = '', '', '', ''
    try:
        found = RE.emails_on_site(site)
        email, grade = RE.pick_best(found)
    except Exception:
        found, email, grade = {}, '', 'none'
    return dict({'restaurant': r.get('restaurant', ''),
                 'pos_hint': r.get('pos_hint', ''),
                 'website': site,
                 'email': email, 'email_grade': grade,
                 'pos_vendor': vendor, 'pos_confidence': conf,
                 'pos_evidence': (ev or '')[:160],
                 'site_loaded': 'yes' if html else 'no'},
                **RE.provenance_of(found, email))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--workers', type=int, default=12)
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(io.open(SRC, encoding='utf-8-sig'))
            if (r.get('website') or '').strip()]
    done = set()
    if os.path.exists(OUT):
        done = {r['website']
                for r in csv.DictReader(io.open(OUT, encoding='utf-8-sig'))}
    todo = [r for r in rows if r['website'] not in done]
    print('%d verified sites, %d already enriched, %d to do'
          % (len(rows), len(done), len(todo)))
    if not a.run:
        print('\nnothing fetched. pass --run.')
        return
    if not todo:
        return

    new = not os.path.exists(OUT)
    cols = RE.provenance.header_for(OUT, COLS)
    fh = io.open(OUT, 'a', encoding='utf-8', newline='')
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
    if new:
        w.writeheader()
    hit = done_n = 0
    ex = cf.ThreadPoolExecutor(a.workers)
    futs = [ex.submit(work, r) for r in todo]
    try:
        for f in cf.as_completed(futs, timeout=5400):
            done_n += 1
            try:
                res = f.result()
                w.writerow(res)
                fh.flush()
                if '@' in (res.get('email') or ''):
                    hit += 1
            except Exception:
                pass
            if done_n % 20 == 0:
                print('   %d/%d, %d emails' % (done_n, len(todo), hit),
                      flush=True)
    finally:
        fh.close()
        ex.shutdown(wait=False)

    out = list(csv.DictReader(io.open(OUT, encoding='utf-8-sig')))
    em = [r for r in out if '@' in (r.get('email') or '')]
    print()
    print('sites read        : %d' % len(out))
    print('emails found      : %d  (%.0f%%)' % (len(em),
                                                100.0 * len(em) / max(len(out), 1)))
    print('email grade       : %s'
          % dict(collections.Counter(r.get('email_grade') for r in em)))
    print('POS re-confirmed  : %s'
          % dict(collections.Counter(r.get('pos_vendor') or '(none)'
                                     for r in out)))


if __name__ == '__main__':
    main()
