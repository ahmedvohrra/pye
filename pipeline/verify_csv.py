"""Verify the `email` column of any CSV with MillionVerifier (Ahmed, 2026-11-25).

For lead batches that are not in the master yet (Apify, Lead Finder exports).
Appends each verdict to data/verified.csv with the given source tag, skips
addresses already in that file, and writes <input>_verified.csv with an
mv_result column. Spends about one credit per checked address.

  python pipeline/verify_csv.py build/x.csv --source apify_lf_2026-11-25
"""
import argparse
import collections
import csv
import os
import sys

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from verify_emails import key, drop_partial_tail, OUT, COLS   # noqa: E402

CREDITS = 'https://api.millionverifier.com/api/v3/credits'


def credits(k):
    try:
        return requests.get(CREDITS, params={'api': k}, timeout=30).json().get('credits')
    except requests.RequestException:
        return 'unavailable (network)'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv')
    ap.add_argument('--source', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.csv, encoding='utf-8-sig')))
    done = {}
    if os.path.exists(OUT):
        done = {r['email'].lower(): r['result'] for r in csv.DictReader(open(OUT, encoding='utf-8-sig'))}
    todo = sorted({r['email'].strip().lower() for r in rows if r.get('email')} - set(done))
    k = key()
    print('%d rows, %d to check, credits before: %s'
          % (len(rows), len(todo), credits(k)),
          flush=True)
    drop_partial_tail(OUT)
    with open(OUT, 'a', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
        s = requests.Session()
        for em in todo:
            try:
                d = s.get('https://api.millionverifier.com/api/v3/', params={'api': k, 'email': em},
                          timeout=60).json()
            except requests.RequestException:
                continue                       # not recorded, so a re-run retries it
            w.writerow({'email': em, 'result': d.get('result'), 'subresult': d.get('subresult'),
                        'role': d.get('role'), 'free': d.get('free'), 'source': a.source, 'sequence': ''})
            fh.flush()
            done[em] = d.get('result')
    print('credits after:', credits(k))
    out = a.csv.replace('.csv', '_verified.csv')
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) + ['mv_result'])
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, mv_result=done.get(r['email'].strip().lower(), '')))
    print(collections.Counter(done.get(r['email'].strip().lower()) for r in rows), '->', out)


if __name__ == '__main__':
    main()
