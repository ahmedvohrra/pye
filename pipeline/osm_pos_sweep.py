"""Free nationwide sweep: POS on every single-site OSM restaurant website we
have never scanned, looking for the vendors Jegil's rule passes at one site.

Measured 2026-11-10 in Phoenix: 18 of ~1,620 single-site restaurant sites
(1.1%) linked SkyTab or SpotOn ordering, and 12 of those 18 published an
email. OSM holds 77,376 such sites that never went through pos_detect, so this
is the largest free pool of ICP-passing single sites we know of.

Homepage only, one fetch per site, so it is fast. The email crawl runs only on
Shift4-family and SpotOn hits, the rows that pass the rule. The matched string
is kept in pos_evidence, as CLAUDE.md requires for every fingerprint.

Resumable: results are appended to OUT as they land and a restart skips
domains already there.

  python osm_pos_sweep.py [--limit N] [--workers 32]
"""
import argparse
import concurrent.futures as cf
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pos_detect as P            # noqa: E402
import restaurant_email as RE     # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TODO = os.path.join(ROOT, 'build', 'osm_pos_sweep_todo.txt')
OUT = os.path.join(ROOT, 'build', 'osm_pos_sweep.csv')
PASS = {'SkyTab', 'Shift4', 'Harbortouch', 'POSitouch', 'Restaurant Manager',
        'Future POS', 'SpotOn'}
FIELDS = ['domain', 'site_loaded', 'pos_vendor', 'pos_confidence',
          'pos_evidence', 'email', 'email_grade'] + RE.provenance.COLUMNS


def work(d):
    site = 'https://' + d
    row = {'domain': d, 'site_loaded': 'no'}
    try:
        html = P.fetch(site, timeout=8, deadline=15)
    except Exception:
        html = ''
    if not html:
        return row
    row['site_loaded'] = 'yes'
    v, c, ev, _ = P.detect(html)
    row.update(pos_vendor=v or '', pos_confidence=c or '',
               pos_evidence=(ev or '')[:200])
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
    ap.add_argument('--workers', type=int, default=32)
    ap.add_argument('--todo', default=TODO)
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    TODO_, OUT_ = a.todo, a.out
    todo = [l.strip() for l in open(TODO_, encoding='utf-8') if l.strip()]
    done = set()
    if os.path.exists(OUT_):
        done = {r['domain'] for r in csv.DictReader(open(OUT_, encoding='utf-8'))}
    todo = [d for d in todo if d not in done]
    if a.limit:
        todo = todo[:a.limit]
    print('%d done, %d to scan' % (len(done), len(todo)), flush=True)
    new = not os.path.exists(OUT_)
    fh = open(OUT_, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, FIELDS, extrasaction='ignore')
    if new:
        w.writeheader()
    n = hits = 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(work, d) for d in todo]
        for f in cf.as_completed(futs):
            try:
                r = f.result()
            except Exception:
                continue
            w.writerow(r)
            fh.flush()
            n += 1
            hits += r.get('pos_vendor') in PASS
            if n % 1000 == 0:
                print('%d scanned, %d Shift4/SpotOn' % (n, hits), flush=True)
    print('finished: %d scanned, %d Shift4/SpotOn' % (n, hits), flush=True)


if __name__ == '__main__':
    main()
