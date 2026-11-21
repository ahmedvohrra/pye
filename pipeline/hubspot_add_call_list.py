"""Add the SDR call list to Jegil's HubSpot (Ahmed, 2026-11-18).

New emails become contacts: email, name, job title, company, phone, city,
state, website, lifecycle stage lead, Lead status New. Contacts that already
exist get ONLY Lead status set to New (Ahmed's call), nothing else changed.
Then every row is read back.

  python pipeline/hubspot_add_call_list.py build/sdr_call_list_test200.csv
"""
import csv
import os
import sys
import time

import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TOK = next(l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env'), encoding='utf-8')
           if l.startswith('HUBSPOT_TOKEN='))
H = {'Authorization': 'Bearer ' + TOK}
API = 'https://api.hubapi.com/crm/v3/objects/contacts/batch/'


def post(path, body):
    for attempt in range(6):
        try:
            r = requests.post(API + path, headers=H, json=body, timeout=60)
        except requests.RequestException:
            time.sleep(5 + 5 * attempt)
            continue
        if r.status_code == 429:
            time.sleep(5 + 5 * attempt)
            continue
        return r
    sys.exit('HubSpot %s failed after retries' % path)


def main():
    rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
    emails = [r['Email'].strip().lower() for r in rows]
    existing = {}
    for i in range(0, len(emails), 100):
        r = post('read', {'idProperty': 'email', 'properties': ['email'],
                          'inputs': [{'id': e} for e in emails[i:i + 100]]})
        for x in r.json().get('results', []):
            existing[x['properties']['email'].lower()] = x['id']

    new = []
    for r in rows:
        e = r['Email'].strip().lower()
        if e in existing:
            continue
        first, _, last = (r['Contact'] or '').strip().partition(' ')
        props = {'email': e, 'company': r['Business'], 'phone': r['Phone'], 'city': r['City'],
                 'state': r['State'], 'website': r['Website'], 'jobtitle': r['Title'],
                 'firstname': first, 'lastname': last,
                 'lifecyclestage': 'lead', 'hs_lead_status': 'NEW'}
        new.append({'properties': {k: v for k, v in props.items() if v}})
    made = 0
    for i in range(0, len(new), 100):
        r = post('create', {'inputs': new[i:i + 100]})
        if r.status_code not in (200, 201, 207):
            sys.exit('create failed: %s %s' % (r.status_code, r.text[:300]))
        made += len(r.json().get('results', []))
        for err in r.json().get('errors', []):
            print('  error:', err.get('message', '')[:200])
    print('created', made, 'of', len(new))

    upd = [{'id': cid, 'properties': {'hs_lead_status': 'NEW'}} for cid in existing.values()]
    if upd:
        r = post('update', {'inputs': upd})
        print('existing set to New:', len(r.json().get('results', [])), 'of', len(upd),
              '' if r.status_code in (200, 207) else r.text[:300])

    ok = 0
    for i in range(0, len(emails), 100):
        r = post('read', {'idProperty': 'email', 'properties': ['email', 'hs_lead_status', 'phone'],
                          'inputs': [{'id': e} for e in emails[i:i + 100]]})
        ok += sum(1 for x in r.json().get('results', []) if x['properties'].get('hs_lead_status') == 'NEW')
    print('read back: %d of %d have Lead status New' % (ok, len(emails)))


if __name__ == '__main__':
    main()
