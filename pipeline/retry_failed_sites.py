"""Retry the operators whose website never loaded the first time.

osm_new_operators_enriched.csv holds 2,009 operators, every one with 3+ stores
on OSM, so every one passes Jegil's location rule on size alone. 390 of them
carry `site_loaded=no`: the fetch failed, so we never read their page and
therefore never looked for a POS or an email. That is not the same as "we
looked and there was nothing", and it is worth separating the two.

A first fetch fails for reasons that often do not repeat: a slow server, a
transient DNS failure, a redirect chain that timed out. So this retries only
those 390, with roughly double the patience of the original run (timeout 8 ->
16, deadline 25 -> 50), and leaves the 1,619 that already succeeded alone.

Free. It fetches public web pages and calls no paid API.

Results go to their own file rather than overwriting the original, so a bad
run cannot destroy work that took hours. Merge with --merge once the numbers
look right.

  python retry_failed_sites.py                 report what would be retried
  python retry_failed_sites.py --run           do it
  python retry_failed_sites.py --merge         fold results into the main file
"""
import argparse
import concurrent.futures as cf
import csv
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402
import restaurant_email as RE                                # noqa: E402

MAIN = os.path.join(ROOT, 'data', 'locations',
                    'osm_new_operators_enriched.csv')
OUT = os.path.join(ROOT, 'data', 'locations', 'osm_retry_failed.csv')


def failed(rows):
    return [r for r in rows
            if (r.get('site_loaded') or '').strip().lower() != 'yes'
            and (r.get('website') or '').strip()]


def work(r):
    """Same two steps as enrich_new_operators.work, with more patience."""
    site = r['website']
    try:
        html = P.fetch(site, timeout=16, deadline=50)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--merge', action='store_true')
    ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    rows = list(csv.DictReader(open(MAIN, encoding='utf-8-sig')))
    fields = list(rows[0].keys())
    todo = failed(rows)
    print('%d operators on file, %d never loaded' % (len(rows), len(todo)))

    if a.merge:
        if not os.path.exists(OUT):
            sys.exit('nothing to merge; run with --run first')
        got = {r['website']: r
               for r in csv.DictReader(open(OUT, encoding='utf-8-sig'))}
        won = sum(1 for r in got.values() if '@' in (r.get('email') or ''))
        print('retry file holds %d rows, %d now have an email' % (len(got), won))
        shutil.copy(MAIN, MAIN + '.pre-retry')
        print('backup written: %s' % (MAIN + '.pre-retry'))
        merged = [got.get(r['website'], r) for r in rows]
        fields += [c for c in RE.provenance.COLUMNS if c not in fields]
        with open(MAIN, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction='ignore')
            w.writeheader()
            w.writerows(merged)
        after = sum(1 for r in merged if '@' in (r.get('email') or ''))
        before = sum(1 for r in rows if '@' in (r.get('email') or ''))
        print('emails on file: %d -> %d  (+%d)' % (before, after, after - before))
        return

    if not a.run:
        print('\nwould retry %d sites. nothing fetched. pass --run.' % len(todo))
        for r in todo[:8]:
            print('   %-44s %s' % (r['website'][:44], (r.get('name') or '')[:26]))
        return

    done_sites = set()
    if os.path.exists(OUT):
        done_sites = {r['website']
                      for r in csv.DictReader(open(OUT, encoding='utf-8-sig'))}
    todo = [r for r in todo if r['website'] not in done_sites]
    if a.limit:
        todo = todo[:a.limit]
    print('%d already retried, %d to go' % (len(done_sites), len(todo)),
          flush=True)

    new_file = not os.path.exists(OUT)
    out_fields = RE.provenance.header_for(OUT, fields)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=out_fields, extrasaction='ignore')
    if new_file:
        w.writeheader()
    hit = done = 0
    ex = cf.ThreadPoolExecutor(a.workers)
    futs = [ex.submit(work, r) for r in todo]
    try:
        for f in cf.as_completed(futs, timeout=7200):
            done += 1
            try:
                res = f.result()
                w.writerow(res)
                fh.flush()
                if '@' in (res.get('email') or ''):
                    hit += 1
            except Exception:
                pass
            if done % 25 == 0:
                print('   %d/%d done, %d emails found'
                      % (done, len(todo), hit), flush=True)
    finally:
        fh.close()
        ex.shutdown(wait=False)
    print('retried %d, found %d emails' % (done, hit))
    print('nothing merged yet. check the numbers, then --merge.')


if __name__ == '__main__':
    main()
