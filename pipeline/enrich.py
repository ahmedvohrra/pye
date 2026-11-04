"""Email waterfall for FDD-sourced franchisee lists.

Order matters, and it is ordered by cost, not by hope:

  step 0  FDD-native email      free      already done by build_leads.py
  step 1  LinkedIn URL via SERP ~$0.001   linkedin_find.py, run this first
  step 2  FullEnrich            ~$0.058   best email coverage; takes linkedin_url
  step 3  BetterContact         ~$0.049   second opinion; tuned for mobile
  step 4  give up               free      mark and move on, do not guess

Never guess a domain and never pattern-build first.last@domain for this data.
Franchisee entities are shell LLCs with no web presence; measured 2026-08-31,
that approach produced 55% confident wrong-company matches.

Both providers charge only for found contacts and give 50 free credits.
Run --dry-run first, then a --limit 50 sample, and judge on YOUR numbers.

  python enrich.py leads.csv --dry-run
  python enrich.py leads.csv --provider fullenrich --limit 50 -o enriched.csv
  export FULLENRICH_API_KEY=...   /   export BETTERCONTACT_API_KEY=...
"""
import argparse
import csv
import json
import os
import sys
import time

import requests

import provenance

CACHE_PATH = 'enrich_cache.json'

# MEASURED 2026-09-06, and the reason this whole step is now optional.
# These providers resolve person -> company -> domain -> first.last@domain. When
# the company on a franchisee's LinkedIn is the BRAND, the domain they resolve is
# the FRANCHISOR's. Three Jersey Mike's franchisees came back as
# robert.tedesco@jerseymikes.com / scott.agan@jerseymikes.com /
# allan.simmons@jerseymikes.com -- corporate, not the operator, and one was
# labelled DELIVERABLE. Mailing those reaches the franchisor, not the buyer.
# So any result on the brand's own domain is rejected, not returned.
FRANCHISOR_DOMAINS = {
    'jerseymikes.com', 'dunkin.com', 'dunkindonuts.com', 'inspirebrands.com',
    'wingstop.com', 'subway.com', 'papajohns.com', 'arbys.com', 'sonicdrivein.com',
    'churchs.com', 'hardees.com', 'carlsjr.com', 'bojangles.com', 'applebees.com',
    'buffalowildwings.com', 'blazepizza.com', '7brew.com',
}
FREE_MAIL = {
    'gmail.com', 'yahoo.com', 'aol.com', 'hotmail.com', 'outlook.com',
    'comcast.net', 'icloud.com', 'me.com', 'msn.com', 'live.com',
    'verizon.net', 'sbcglobal.net', 'cox.net', 'att.net', 'bellsouth.net',
}


# --------------------------------------------------------------- cache
def load_cache():
    if os.path.exists(CACHE_PATH):
        try:
            return json.load(open(CACHE_PATH, encoding='utf-8'))
        except Exception:
            return {}
    return {}


def save_cache(c):
    json.dump(c, open(CACHE_PATH, 'w', encoding='utf-8'), indent=0)


def ckey(row):
    return '|'.join([row.get('first_name', ''), row.get('last_name', ''),
                     row.get('company_name', ''), row.get('linkedin_url', '')]).lower()


# ----------------------------------------------------------- providers
def fullenrich(row, key):
    """POST an enrichment, then poll. Returns (email, source) or (None, reason)."""
    payload = {'datas': [{
        'firstname': row.get('first_name', ''),
        'lastname': row.get('last_name', ''),
        'company_name': row.get('company_name', ''),
        'linkedin_url': row.get('linkedin_url', '') or None,
        'enrich_fields': ['contact.emails'],
    }]}
    h = {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}
    r = requests.post('https://app.fullenrich.com/api/v1/contact/enrich/bulk',
                      json=payload, headers=h, timeout=60)
    if r.status_code >= 300:
        return None, 'http {}'.format(r.status_code)
    eid = (r.json() or {}).get('enrichment_id')
    if not eid:
        return None, 'no enrichment_id'
    for _ in range(30):
        time.sleep(4)
        g = requests.get('https://app.fullenrich.com/api/v1/contact/enrich/bulk/' + eid,
                         headers=h, timeout=60)
        if g.status_code >= 300:
            continue
        j = g.json() or {}
        if j.get('status') in ('FINISHED', 'finished', 'COMPLETED'):
            for d in j.get('datas', []):
                for e in (d.get('contact', {}) or {}).get('emails', []) or []:
                    if e.get('email'):
                        return e['email'].lower(), 'fullenrich'
            return None, 'not found'
    return None, 'timeout'


def bettercontact(row, key):
    payload = {'data': [{
        'first_name': row.get('first_name', ''),
        'last_name': row.get('last_name', ''),
        'company_name': row.get('company_name', ''),
        'linkedin_url': row.get('linkedin_url', '') or None,
    }], 'enrich_email_address': True, 'enrich_phone_number': False}
    r = requests.post('https://app.bettercontact.rocks/api/v2/async?api_key=' + key,
                      json=payload, timeout=60)
    if r.status_code >= 300:
        return None, 'http {}'.format(r.status_code)
    rid = (r.json() or {}).get('id')
    if not rid:
        return None, 'no request id'
    for _ in range(30):
        time.sleep(4)
        g = requests.get('https://app.bettercontact.rocks/api/v2/async/{}?api_key={}'.format(rid, key),
                         timeout=60)
        if g.status_code >= 300:
            continue
        j = g.json() or {}
        if j.get('status') == 'terminated':
            for d in j.get('data', []):
                if d.get('contact_email_address'):
                    return d['contact_email_address'].lower(), 'bettercontact'
            return None, 'not found'
    return None, 'timeout'


PROVIDERS = {
    'fullenrich': (fullenrich, 'FULLENRICH_API_KEY', 0.058),
    'bettercontact': (bettercontact, 'BETTERCONTACT_API_KEY', 0.049),
}


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='enriched.csv')
    ap.add_argument('--provider', default='fullenrich',
                    choices=list(PROVIDERS) + ['both'])
    ap.add_argument('--limit', type=int, default=0,
                    help='stop after N lookups (use 50 for the free-credit test)')
    ap.add_argument('--max-spend', type=float, default=25.0)
    ap.add_argument('--dry-run', action='store_true',
                    help='show what would be sent and what it would cost')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    todo = [r for r in rows if not r.get('email')
            and r.get('first_name') and r.get('last_name')]
    order = ['fullenrich', 'bettercontact'] if a.provider == 'both' else [a.provider]

    have_li = sum(1 for r in todo if r.get('linkedin_url'))
    print('{} rows, {} already have an email, {} to enrich'.format(
        len(rows), sum(1 for r in rows if r.get('email')), len(todo)))
    print('  of those, {} have a linkedin_url ({:.0%}) -- the rest go in name+company only,'
          .format(have_li, have_li / max(1, len(todo))))
    print('  which is the weaker input. Run linkedin_find.py first if you have not.')

    n = a.limit or len(todo)
    est = sum(PROVIDERS[p][2] for p in order) * min(n, len(todo))
    print('\nplan: {} lookups x {} = up to ${:.2f} (cap ${:.2f})'.format(
        min(n, len(todo)), '+'.join(order), est, a.max_spend))
    if a.dry_run:
        print('\n--dry-run, nothing sent. Sample payload:')
        if todo:
            r = todo[0]
            print('  ', json.dumps({k: r.get(k, '') for k in
                                    ('first_name', 'last_name', 'company_name', 'linkedin_url')}))
        return

    keys = {}
    for p in order:
        k = os.environ.get(PROVIDERS[p][1])
        if not k:
            sys.exit('missing env var {} for provider {}'.format(PROVIDERS[p][1], p))
        keys[p] = k

    cache = load_cache()
    spend = 0.0
    found = 0
    done = 0
    for r in rows:
        if r.get('email') or not (r.get('first_name') and r.get('last_name')):
            continue
        if a.limit and done >= a.limit:
            break
        k = ckey(r)
        if k in cache:
            r['email'] = cache[k].get('email', '')
            r['email_source'] = cache[k].get('source', '')
            if r['email']:
                # the cache never kept a date, so do not invent one
                r.update(provenance.stamp('', 'person_database:' + r['email_source'],
                                          'n/a', when=provenance.UNKNOWN))
            continue
        for p in order:
            fn, _, cost = PROVIDERS[p]
            if spend + cost > a.max_spend:
                print('spend cap reached'); break
            try:
                email, why = fn(r, keys[p])
            except Exception as e:
                email, why = None, '{}: {}'.format(type(e).__name__, e)
            spend += cost
            if email and email.split('@')[-1] in FRANCHISOR_DOMAINS:
                r['email_source'] = 'rejected: franchisor domain'
                email = None
            if email:
                r['email'] = email
                r['email_source'] = p
                # A database built this address; the business never published
                # it. Recorded so it can never pass as implied consent abroad.
                r.update(provenance.stamp('', 'person_database:' + p, 'n/a'))
                found += 1
                break
            r['email_source'] = why
        cache[k] = {'email': r.get('email', ''), 'source': r.get('email_source', '')}
        done += 1
        if done % 10 == 0:
            save_cache(cache)
            print('  {} looked up, {} found ({:.0%}), ~${:.2f} spent'.format(
                done, found, found / done, spend), flush=True)
    save_cache(cache)

    fields = list(rows[0].keys())
    for extra in ['email', 'email_source'] + provenance.COLUMNS:
        if extra not in fields:
            fields.append(extra)
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    got = [r for r in rows if r.get('email')]
    free = sum(1 for r in got if r['email'].split('@')[-1] in FREE_MAIL)
    print('\nlooked up {}, found {} ({:.0%}), spent ~${:.2f}'.format(
        done, found, found / max(1, done), spend))
    print('total with an email now: {}/{}'.format(len(got), len(rows)))
    print('  personal free-mail: {} ({:.0%} of found)'.format(free, free / max(1, len(got))))
    print('-> ' + a.out)
    print('\nJudge the provider on THIS number, not on its published match rate.')
    print('Below ~30% on a 50-row sample, the segment is the problem, not the vendor;')
    print('switching providers will not fix it. Shift volume to brands whose FDD')
    print('prints contacts, and to independents, where the business has a real domain.')


if __name__ == '__main__':
    main()
