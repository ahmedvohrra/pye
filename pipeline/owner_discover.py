"""Find WHO runs a company, when all we have is the company and its domain.

linkedin_find.py confirms a person we already know. It needs last_name and
skips every row without one, which is every row here: the OSM operators
publish no address and we have never had a name for them.

So this is the step before it. One SERP query per company asks LinkedIn for
a decision maker by title, and the name is read out of the result title,
which LinkedIn renders as "Name - Title - Company".

Why titles and not just the company name: searching a restaurant brand on
LinkedIn returns its line cooks and its baristas first. Naming the titles
that can buy a kiosk is what makes a single query enough.

A name here is not an email. It is the input FullEnrich needs, which is
useless without it. At ~$0.001 a query this is the cheap half; nothing is
bought beyond the search.

  python owner_discover.py in.csv -o out.csv [--limit 25] [--dry-run]
"""
import argparse
import csv
import io
import os
import re
import sys
import time

import requests

TITLES = ('owner', 'founder', 'co-founder', 'president', 'CEO',
          'managing partner', 'director of operations', 'operations manager',
          'general manager')
# LinkedIn renders a profile result as "Name - Title - Company | LinkedIn"
PROFILE = re.compile(r'^([^|]+?)\s*[-–]\s*(.+?)\s*[-–]\s*(.+?)'
                     r'(?:\s*\|\s*LinkedIn)?$')
JUNK = re.compile(r'\b(jobs?|careers?|hiring|posts?|company)\b', re.I)


def serper(q, key):
    r = requests.post('https://google.serper.dev/search',
                      headers={'X-API-KEY': key,
                               'Content-Type': 'application/json'},
                      json={'q': q, 'num': 10}, timeout=30)
    r.raise_for_status()
    return r.json().get('organic') or []


def pick(results, company):
    """The first /in/ profile whose title is one we asked for."""
    cl = re.sub(r'[^a-z0-9]', '', company.lower())
    for res in results:
        link = res.get('link') or ''
        if '/in/' not in link:
            continue
        title = (res.get('title') or '').strip()
        if JUNK.search(title):
            continue
        m = PROFILE.match(title)
        if not m:
            continue
        name, role, comp = (x.strip() for x in m.groups())
        if not any(t.lower() in role.lower() for t in TITLES):
            continue
        # the result must actually be about this company, not a lookalike
        blob = re.sub(r'[^a-z0-9]', '', (comp + ' ' + title).lower())
        if cl[:12] not in blob:
            continue
        parts = name.split()
        if len(parts) < 2:
            continue
        return parts[0], ' '.join(parts[1:]), role, link
    return '', '', '', ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='with_owner.csv')
    ap.add_argument('--company-col', default='company')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    rows = list(csv.DictReader(io.open(a.infile, encoding='utf-8-sig')))
    todo = rows[:a.limit] if a.limit else rows
    titles = ' OR '.join('"%s"' % t for t in TITLES[:5])
    print('%d rows, %d to look up, ~$%.3f at $1/1000 searches'
          % (len(rows), len(todo), len(todo) / 1000.0))

    if a.dry_run:
        for r in todo[:4]:
            print('  q: site:linkedin.com/in "%s" (%s)'
                  % (r.get(a.company_col), titles))
        print()
        print('--dry-run, nothing sent.')
        return

    key = os.environ.get('SERPER_API_KEY')
    if not key:
        for line in io.open(os.path.join(os.path.dirname(__file__), '..',
                                         '.env'), encoding='utf-8'):
            if line.startswith('SERPER_API_KEY='):
                key = line.split('=', 1)[1].strip()
    if not key:
        sys.exit('missing SERPER_API_KEY')

    out = list(rows[0].keys()) + ['first_name', 'last_name', 'title',
                                  'linkedin_url']
    hits = 0
    with io.open(a.out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=out, extrasaction='ignore')
        w.writeheader()
        for r in todo:
            comp = (r.get(a.company_col) or '').strip()
            q = 'site:linkedin.com/in "%s" (%s)' % (comp, titles)
            try:
                first, last, role, link = pick(serper(q, key), comp)
            except Exception as e:
                first = last = role = link = ''
                print('  serp error: %s' % str(e)[:60])
            r = dict(r)
            r.update({'first_name': first, 'last_name': last,
                      'title': role, 'linkedin_url': link})
            w.writerow(r)
            if first:
                hits += 1
                print('  %-28s %s %s, %s' % (comp[:28], first, last, role[:34]))
            else:
                print('  %-28s -' % comp[:28])
            time.sleep(0.2)

    print()
    print('%d of %d got a name  (%.0f%%)  -> %s'
          % (hits, len(todo), 100.0 * hits / len(todo), a.out))


if __name__ == '__main__':
    main()
