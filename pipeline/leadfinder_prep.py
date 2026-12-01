"""Instantly Lead Finder batch (Ahmed, 2026-11-25): pick decision makers, verify.

Input: the Lead Finder CSV export (Search B: restaurants, 26-500 staff).
Keeps owner / founder / CEO / president / COO / VP or director of operations,
drops general managers, assistants and sales/marketing/real estate/culinary
titles and restaurant associations. Verifies the kept addresses with
MillionVerifier (Instantly's own "Verified" is not our gate), appending to
data/verified.csv with source=instantly_leadfinder, and writes
build/leadfinder_<date>.csv with each verdict.

  python pipeline/leadfinder_prep.py <export.csv>            # dry run: counts only
  python pipeline/leadfinder_prep.py <export.csv> --verify   # spends ~1 credit per address
"""
import csv
import datetime as dt
import os
import re
import sys

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from verify_emails import key, drop_partial_tail, OUT, COLS   # noqa: E402

KEEP = re.compile(r'owner|founder|ceo|chief executive|president|\bcoo\b|chief operating|principal|'
                  r'partner|managing director|vp.*operation|vice president.*operation|'
                  r'director of operations|operations director', re.I)
DROP = re.compile(r'assistant|general manager|sales|marketing|real estate|culinary|chef|\bhr\b|human|'
                  r'finance|cfo|accounting|\bit\b|technology|supply', re.I)
NOT_LEAD = re.compile(r'association|alliance\b|\.ai\b|software|consult', re.I)


def pick(rows):
    out = []
    for r in rows:
        t, co = r.get('jobTitle') or '', (r.get('companyName') or '') + ' ' + (r.get('companyDomain') or '')
        if KEEP.search(t) and not DROP.search(t) and not NOT_LEAD.search(co):
            out.append(r)
    return out


def main():
    src = sys.argv[1]
    rows = list(csv.DictReader(open(src, encoding='utf-8-sig')))
    kept = pick(rows)
    print('%d rows, %d decision makers kept' % (len(rows), len(kept)))
    done = {}
    if os.path.exists(OUT):
        done = {r['email'].lower(): r['result'] for r in csv.DictReader(open(OUT, encoding='utf-8-sig'))}
    todo = [r for r in kept if r['Email'].lower() not in done]
    print('%d already verified, %d to check' % (len(kept) - len(todo), len(todo)))
    if '--verify' not in sys.argv:
        return
    k = key()
    cr = requests.get('https://api.millionverifier.com/api/v3/credits', params={'api': k}, timeout=30).json()
    print('MillionVerifier credits before:', cr.get('credits'))
    drop_partial_tail(OUT)
    with open(OUT, 'a', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
        s = requests.Session()
        for r in todo:
            em = r['Email'].strip()
            d = s.get('https://api.millionverifier.com/api/v3/', params={'api': k, 'email': em},
                      timeout=60).json()
            w.writerow({'email': em, 'result': d.get('result'), 'subresult': d.get('subresult'),
                        'role': d.get('role'), 'free': d.get('free'),
                        'source': 'instantly_leadfinder', 'sequence': ''})
            fh.flush()
            done[em.lower()] = d.get('result')
    cr = requests.get('https://api.millionverifier.com/api/v3/credits', params={'api': k}, timeout=30).json()
    print('MillionVerifier credits after:', cr.get('credits'))
    path = os.path.join(ROOT, 'build', 'leadfinder_%s.csv' % dt.date.today())
    with open(path, 'w', encoding='utf-8', newline='') as f:
        cols = ['Email', 'First Name', 'Last Name', 'jobTitle', 'companyName', 'companyDomain',
                'companyHeadCount', 'location', 'Verification Status']
        w = csv.DictWriter(f, fieldnames=cols + ['mv_result'], extrasaction='ignore')
        w.writeheader()
        for r in kept:
            w.writerow(dict(r, mv_result=done.get(r['Email'].lower(), '')))
    from collections import Counter
    print(Counter(done.get(r['Email'].lower()) for r in kept))
    print('->', path)


if __name__ == '__main__':
    main()
