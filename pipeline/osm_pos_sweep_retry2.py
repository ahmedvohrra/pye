"""Second retry of the OSM POS sweep, with a different fetch (Ahmed, 2026-11-25).

osm_pos_sweep.py read 77,353 single-site restaurant homepages over https with
an 8 s timeout; 62,111 did not load, and a retry with the same settings still
failed on 29,361. Many of those are dead, but some only answer on
http://www.<domain>, on plain http, or slowly. This tries those three, with a
longer timeout and fewer workers, and records the same columns, so hits flow
into the same SpotOn / Shift4 handling.

  python pipeline/osm_pos_sweep_retry2.py [--limit N] [--workers 16]
Resumable: appends to build/osm_pos_sweep_retry2.csv and skips domains in it.
"""
import argparse
import concurrent.futures as cf
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402
import restaurant_email as RE                                # noqa: E402
from osm_pos_sweep import PASS, FIELDS                       # noqa: E402

ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'build', 'osm_pos_sweep_retry.csv')
OUT = os.path.join(ROOT, 'build', 'osm_pos_sweep_retry2.csv')


def work(d):
    row = {'domain': d, 'site_loaded': 'no'}
    for site in ('http://www.' + d, 'http://' + d, 'https://www.' + d):
        try:
            html = P.fetch(site, timeout=15, deadline=25)
        except Exception:
            html = ''
        if html:
            break
    if not html:
        return row
    row['site_loaded'] = 'yes'
    v, c, ev, _ = P.detect(html)
    row.update(pos_vendor=v or '', pos_confidence=c or '', pos_evidence=(ev or '')[:200])
    if v in PASS:
        try:
            found = RE.emails_on_site(site)
            e, g = RE.pick_best(found)
            row.update(email=e or '', email_grade=g)
            row.update(RE.provenance_of(found, e))
        except Exception:
            pass
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=16)
    a = ap.parse_args()
    todo = [r['domain'] for r in csv.DictReader(open(SRC, encoding='utf-8')) if r['site_loaded'] == 'no']
    done = {r['domain'] for r in csv.DictReader(open(OUT, encoding='utf-8'))} if os.path.exists(OUT) else set()
    todo = [d for d in todo if d not in done]
    if a.limit:
        todo = todo[:a.limit]
    print('%d done, %d to try' % (len(done), len(todo)), flush=True)
    new = not os.path.exists(OUT)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, FIELDS, extrasaction='ignore')
    if new:
        w.writeheader()
    n = loaded = hits = 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for f in cf.as_completed([ex.submit(work, d) for d in todo]):
            try:
                r = f.result()
            except Exception:
                continue
            w.writerow(r)
            fh.flush()
            n += 1
            loaded += r['site_loaded'] == 'yes'
            hits += r.get('pos_vendor') in PASS
            if n % 500 == 0:
                print('%d tried, %d loaded, %d Shift4/SpotOn' % (n, loaded, hits), flush=True)
    print('finished: %d tried, %d loaded, %d Shift4/SpotOn' % (n, loaded, hits), flush=True)


if __name__ == '__main__':
    main()
