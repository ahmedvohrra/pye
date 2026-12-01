"""Pick up to 3 corporate people per big chain from a Leads Finder pull (2026-11-26).

The jobTitles filter in bulkleads/leads-finder is loose: a 5-chain test
returned HR, legal and real estate VPs, and some people whose email sits on
another company's domain. This keeps only:

  - email on the chain's own domain (or a parent listed in PARENT)
  - titles that own in-store ordering: IT/digital first, then operations,
    then CEO/President/COO
  - at most 3 per chain

  python pipeline/enterprise_pick.py build/lf_enterprise.json -o build/enterprise_pick.csv
"""
import argparse
import collections
import csv
import json
import re

DROP = re.compile(r'legal|counsel|human|talent|people|payroll|real estate|construction|design|'
                  r'finance|treasur|account|tax|supply|purchas|quality|media|communication|'
                  r'international|culture|administrat|development|marketing(?!.*tech)', re.I)
TECH = re.compile(r'\bcio\b|\bcto\b|information|technology|digital|innovation|omnichannel|'
                  r'loyalty|transformation|business systems', re.I)
OPS = re.compile(r'operat|\bcoo\b|franchise', re.I)
TOP = re.compile(r'\bceo\b|chief executive|(?<!vice )(?<!Vice )president|founder|owner', re.I)
PARENT = {'elpolloloco.com': {'elpolloloco.com'}}


def rank(title):
    if DROP.search(title) and not TECH.search(title):
        return None
    if TECH.search(title):
        return 0
    if OPS.search(title):
        return 1
    if TOP.search(title):
        return 2
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('json')
    ap.add_argument('-o', '--out', required=True)
    ap.add_argument('--per', type=int, default=3)
    a = ap.parse_args()
    items = [x for x in json.load(open(a.json, encoding='utf-8')) if not x.get('_empty')]
    seen, picks = set(), []
    for x in items:
        dom = (x.get('company_domain') or '').lower()
        em = (x.get('email') or '').lower()
        r = rank(x.get('title') or '')
        if not em or em in seen or r is None or em.split('@')[-1] not in PARENT.get(dom, {dom}):
            continue
        seen.add(em)
        picks.append((dom, r, x))
    picks.sort(key=lambda t: (t[0], t[1]))
    n = collections.Counter()
    rows = []
    for dom, r, x in picks:
        if n[dom] >= a.per:
            continue
        n[dom] += 1
        rows.append({'email': x['email'], 'first_name': x.get('first_name', ''),
                     'last_name': x.get('last_name', ''), 'title': x.get('title', ''),
                     'company_name': x.get('company_name', ''), 'company_domain': dom,
                     'city': x.get('city', ''), 'state': x.get('state', ''),
                     'lf_status': x.get('email_status', ''), 'pick': ['tech', 'ops', 'top'][r]})
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print('%d raw, %d kept across %d chains -> %s' % (len(items), len(rows), len(n), a.out))
    print(collections.Counter(r['pick'] for r in rows))


if __name__ == '__main__':
    main()
