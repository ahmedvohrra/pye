"""Owner-level emails for operators we hold a website for, via Apify Leads Finder.

Measured on 2026-11-07. The OSM operators (3-15 stores on one website) publish
no address: 92% have only a contact form. A domain-only Apify actor
(snipercoder bulk decision makers) returned 0 of 50. bulkleads/leads-finder,
keyed on company domain, returned contacts for 7 of 10 test domains, owners
and CEOs among them, for $0.03. Price read live: $0.000475 per lead.

Ahmed allowed running Apify through the API on 2026-11-07 (see CLAUDE.md).
Phones are dropped on arrival: we cannot call anyone and do not keep them.

  python apify_leads_finder.py DOMAINS.txt -o OUT.json [--cap 5]
"""
import argparse
import json
import os
import time

import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ACTOR = 'bulkleads~leads-finder'
SENIORITY = ['owner', 'founder', 'c_suite', 'partner', 'vp', 'director']
BATCH = 100


def token():
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('APIFY_TOKEN='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('APIFY_TOKEN missing from .env')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('domains')
    ap.add_argument('-o', '--out', required=True)
    ap.add_argument('--cap', type=float, default=5.0, help='max USD for the run')
    ap.add_argument('--titles', help='file of job titles, one per line (big chains: keeps the pull small)')
    a = ap.parse_args()

    doms = sorted({d.strip().lower() for d in open(a.domains, encoding='utf-8') if d.strip()})
    titles = [t.strip() for t in open(a.titles, encoding='utf-8') if t.strip()] if a.titles else []
    h = {'Authorization': 'Bearer ' + token()}
    # One search over 1,391 domains timed out at the provider ("narrow it
    # with more filters"), so the list goes in batches, each its own run.
    # Resumable: results are appended to OUT after every batch.
    items = json.load(open(a.out, encoding='utf-8')) if os.path.exists(a.out) else []
    done = {(x.get('_batch_domain') or '') for x in items}
    spent = 0.0
    for i in range(0, len(doms), BATCH):
        chunk = doms[i:i + BATCH]
        if chunk[0] in done:
            continue
        if spent >= a.cap:
            print('cap reached, stopping', flush=True)
            break
        r = requests.post('https://api.apify.com/v2/acts/%s/runs' % ACTOR,
                          params={'maxTotalChargeUsd': a.cap - spent}, headers=h, timeout=60,
                          json={'companyDomains': chunk, 'seniority': SENIORITY,
                                'maxLeads': 5000, 'onlyWithPhone': False,
                                'includeInvalidEmails': False, 'emailThemNow': False,
                                **({'jobTitles': titles, 'country': ['United States']} if titles else {})}).json()
        if 'error' in r:
            raise SystemExit(r['error'])
        run = r['data']
        while True:
            time.sleep(10)
            s = requests.get('https://api.apify.com/v2/actor-runs/' + run['id'],
                             headers=h, timeout=30).json()['data']
            if s['status'] not in ('READY', 'RUNNING'):
                break
        got, off = [], 0
        while True:
            page = requests.get('https://api.apify.com/v2/datasets/%s/items' % s['defaultDatasetId'],
                                params={'clean': 1, 'offset': off, 'limit': 1000},
                                headers=h, timeout=120).json()
            if not page:
                break
            got += page
            off += len(page)
        for x in got:
            for k in list(x):
                if 'phone' in k.lower():
                    x.pop(k)
            x['_batch_domain'] = chunk[0]
        if not got:
            got = [{'_batch_domain': chunk[0], '_empty': True}]
        items += got
        spent += s.get('usageTotalUsd') or 0
        json.dump(items, open(a.out, 'w', encoding='utf-8'), indent=1)
        print('batch %d: %s, %d leads, $%.3f so far' % (i // BATCH + 1, s['status'],
              len(got), spent), flush=True)
    print('done: %d leads, $%.3f -> %s' % (sum(1 for x in items if not x.get('_empty')),
                                          spent, a.out), flush=True)


if __name__ == '__main__':
    main()
