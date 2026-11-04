"""Enrich operators found by osm_discover.py: POS and a published email.

Input:  data/locations/osm_new_operators.csv
Output: data/locations/osm_new_operators_enriched.csv

Same two steps every row in our list went through, reused as-is:
  pos_detect.fetch / detect        -> pos_vendor, pos_confidence, pos_evidence
  restaurant_email.emails_on_site  -> best published address and its grade

Nothing is guessed. An operator with no readable POS or no published address
is kept with the gap written down, so it can go to a paid enrichment step later
instead of being invented here.

Every operator here already has 3-15 stores, so every one passes Jegil's
location rule regardless of POS. The POS only decides the sequence and copy.

  python enrich_new_operators.py [--limit N] [--workers 16]
"""
import argparse, csv, os, sys, collections
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pos_detect as P
import restaurant_email as RE

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'data', 'locations', 'osm_new_operators.csv')
OUT = os.path.join(ROOT, 'data', 'locations', 'osm_new_operators_enriched.csv')


def work(r):
    site = r['website']
    try:
        html = P.fetch(site, timeout=8, deadline=25)
        vendor, conf, ev, allv = P.detect(html)
    except Exception:
        html, vendor, conf, ev, allv = '', '', '', '', ''
    try:
        found = RE.emails_on_site(site)
        email, grade = RE.pick_best(found)
    except Exception:
        found, email, grade = {}, '', 'none'
    out = dict(r)
    out.update({'site_loaded': 'yes' if html else 'no',
                'pos_vendor': vendor, 'pos_confidence': conf,
                'pos_evidence': (ev or '')[:160], 'pos_all': allv,
                'email': email, 'email_grade': grade})
    out.update(RE.provenance_of(found, email))
    return out


FIELDS_EXTRA = ['site_loaded', 'pos_vendor', 'pos_confidence', 'pos_evidence',
                'pos_all', 'email', 'email_grade'] + RE.provenance.COLUMNS


def main():
    """Resumable: each result is appended as soon as it arrives, and a restart
    skips websites already in the output. The first full run (2026-09-16) was
    cut off at ~800 of 2,009 by a session ending and, writing only at the end,
    kept nothing."""
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=16)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(SRC, encoding='utf-8')))
    fields = list(rows[0].keys()) + FIELDS_EXTRA

    done_sites = set()
    if os.path.exists(OUT):
        done_sites = {r['website'] for r in csv.DictReader(open(OUT, encoding='utf-8'))}
    todo = [r for r in rows if r['website'] not in done_sites]
    if a.limit:
        todo = todo[:a.limit]
    print('%d operators, %d already done, %d to go' % (len(rows), len(done_sites), len(todo)), flush=True)

    new_file = not os.path.exists(OUT)
    fields = RE.provenance.header_for(OUT, fields)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=fields, extrasaction='ignore')
    if new_file:
        w.writeheader()

    done = 0
    ex = cf.ThreadPoolExecutor(a.workers)
    futs = [ex.submit(work, r) for r in todo]
    try:
        for f in cf.as_completed(futs, timeout=7200):
            done += 1
            try:
                w.writerow(f.result())
                fh.flush()
            except Exception:
                pass
            if done % 100 == 0:
                print('  %d/%d' % (done, len(todo)), flush=True)
    except cf.TimeoutError:
        print('stopped at the time limit, %d unread' % (len(todo) - done), flush=True)
    ex.shutdown(wait=False, cancel_futures=True)
    fh.close()

    res = list(csv.DictReader(open(OUT, encoding='utf-8')))
    print('\n%d enriched in total -> %s' % (len(res), OUT))
    print('site loaded:  %d' % sum(r['site_loaded'] == 'yes' for r in res))
    print('POS (high):   %d  %s' % (sum(r['pos_confidence'] == 'high' for r in res),
                                     collections.Counter(r['pos_vendor'] for r in res if r['pos_confidence'] == 'high').most_common(8)))
    print('email found:  %d  %s' % (sum(bool(r['email']) for r in res),
                                     collections.Counter(r['email_grade'] for r in res if r['email']).most_common()))
    print('both:         %d' % sum(bool(r['email']) and r['pos_confidence'] == 'high' for r in res))
    os._exit(0)


if __name__ == '__main__':
    main()
