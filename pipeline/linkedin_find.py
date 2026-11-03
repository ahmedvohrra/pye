"""Find a franchisee's LinkedIn profile before paying for enrichment.

Why this step exists: both enrichers hit far harder with a linkedin_url than with
name + company. And for this data there is an unusually precise key -- these
operators put the franchisee LLC in their own LinkedIn headline. Real example:

    FDD row   Scott Agan | Capstone Hospitality Group, LLC | Katy TX | 6 units
    LinkedIn  "Scott Agan - Managing Partner - Capstone Hospitality Group LLC
               Jersey Mike's Subs"

Both FDD fields appear verbatim, so matching on the LLC name is high precision,
unlike domain guessing which produced 55% wrong-company hits.

Expect a LOW hit rate. Spot-checking a random sample of the Jersey Mike's 4-20
band found profiles mainly for the larger, more visible operators; most small
shell LLCs have no LinkedIn presence at all. Treat 15-30% as the realistic band
and let the run tell you the real number. It is still worth doing because it is
~$0.001 a row and it upgrades the rows it does hit.

Needs a SERP key (Serper.dev is ~$1 / 1,000 searches):
    export SERPER_API_KEY=...

    python linkedin_find.py leads.csv --brand "Jersey Mike" -o with_li.csv
"""
import argparse
import csv
import json
import os
import re
import sys
import time

import requests

PROFILE = re.compile(r'https?://(?:[a-z]{2,3}\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+')
COMPANY = re.compile(r'https?://(?:[a-z]{2,3}\.)?linkedin\.com/company/[A-Za-z0-9\-_%\']+')
SUFFIX = re.compile(r',?\s*(LLC|L\.L\.C\.?|INC\.?|CORP\.?|LTD\.?|CO\.?)\s*$', re.I)


def serper(q, key):
    r = requests.post('https://google.serper.dev/search',
                      headers={'X-API-KEY': key, 'Content-Type': 'application/json'},
                      json={'q': q, 'num': 10}, timeout=45)
    if r.status_code >= 300:
        return []
    j = r.json() or {}
    out = []
    for block in ('organic', 'peopleAlsoAsk'):
        for it in j.get(block, []) or []:
            out.append((it.get('link', ''), it.get('title', ''), it.get('snippet', '')))
    return out


def tokens(s):
    return {t for t in re.findall(r"[A-Za-z']{3,}", (s or '').lower())}


def pick(results, first, last, company, brand):
    """Accept a profile only if the person's surname AND a distinctive company
    token both appear. Prevents matching a random namesake."""
    comp_tok = tokens(SUFFIX.sub('', company)) - tokens(brand) - {'subs', 'group', 'holdings',
                                                                 'management', 'enterprises',
                                                                 'restaurants', 'foods', 'company'}
    best = None
    for link, title, snippet in results:
        m = PROFILE.search(link or '')
        if not m:
            continue
        hay = tokens(title) | tokens(snippet)
        if last.lower() not in hay:
            continue
        if comp_tok and not (comp_tok & hay):
            continue
        return m.group(0), 'profile:name+company'
    # fall back to a company page, still useful context for the enricher
    for link, title, snippet in results:
        m = COMPANY.search(link or '')
        if not m:
            continue
        hay = tokens(title) | tokens(snippet)
        if comp_tok and (comp_tok & hay):
            best = (m.group(0), 'company-page')
    return best or (None, 'no confident match')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='with_linkedin.csv')
    ap.add_argument('--brand', default='')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--company-col', default='company_name')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    todo = [r for r in rows if r.get('last_name') and not r.get('linkedin_url')]
    n = a.limit or len(todo)
    print('{} rows, {} to look up, ~${:.2f} at $1/1000 searches'.format(
        len(rows), min(n, len(todo)), min(n, len(todo)) / 1000.0))

    if a.dry_run:
        for r in todo[:5]:
            comp = SUFFIX.sub('', r.get(a.company_col, ''))
            print('  q: site:linkedin.com "{}" "{}" {}'.format(
                comp, r.get('last_name', ''), a.brand))
        print('\n--dry-run, nothing sent.')
        return

    key = os.environ.get('SERPER_API_KEY')
    if not key:
        sys.exit('missing SERPER_API_KEY')

    hits = 0
    done = 0
    for r in rows:
        if not r.get('last_name') or r.get('linkedin_url'):
            continue
        if a.limit and done >= a.limit:
            break
        comp = SUFFIX.sub('', r.get(a.company_col, '')).strip()
        first = r.get('first_name', '')
        last = r.get('last_name', '')
        q = 'site:linkedin.com "{}" {} {}'.format(comp, last, a.brand).strip()
        try:
            res = serper(q, key)
        except Exception as e:
            res, = ([],)
            print('  serp error:', e)
        url, why = pick(res, first, last, comp, a.brand)
        if not url:                       # second pass: person + brand, no LLC
            q2 = 'site:linkedin.com/in "{} {}" {}'.format(first, last, a.brand).strip()
            try:
                url, why = pick(serper(q2, key), first, last, comp, a.brand)
            except Exception:
                pass
        r['linkedin_url'] = url or ''
        r['linkedin_match'] = why
        if url:
            hits += 1
        done += 1
        if done % 10 == 0:
            print('  {} searched, {} matched ({:.0%})'.format(done, hits, hits / done), flush=True)
        time.sleep(0.3)

    fields = list(rows[0].keys())
    for extra in ('linkedin_url', 'linkedin_match'):
        if extra not in fields:
            fields.append(extra)
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    print('\nsearched {}, matched {} ({:.0%}) -> {}'.format(
        done, hits, hits / max(1, done), a.out))
    print('Now run enrich.py; the matched rows are the ones worth paying for first.')


if __name__ == '__main__':
    main()
