"""Add the Owner mobiles tab to Jegil's HubSpot (Ahmed, 2026-11-30; SDR said yes).

New emails become contacts: name, email, job title, company, city, state,
website, mobilephone, lifecycle lead, Lead status New. Existing contacts get
Lead status New, plus mobilephone only where they have none. Contacts past the
lead stage or with a deal are skipped. Every row is read back at the end.

Uses curl, because python requests hung on HubSpot from this machine.

  python pipeline/hubspot_add_owner_mobiles.py build/owner_mobiles_sheet.csv
"""
import csv
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TOK = next(l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env'), encoding='utf-8')
           if l.startswith('HUBSPOT_TOKEN='))
API = 'https://api.hubapi.com/crm/v3/objects/contacts/batch/'


def post(path, body):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(body, f)
    try:
        for _ in range(4):
            out = subprocess.run(['curl', '-s', '-m', '90', '-H', 'Authorization: Bearer ' + TOK,
                                  '-H', 'Content-Type: application/json',
                                  '--data-binary', '@' + f.name, API + path],
                                 capture_output=True, text=True, encoding='utf-8').stdout
            try:
                j = json.loads(out)
            except ValueError:
                continue
            if j.get('category') == 'RATE_LIMITS':
                continue
            return j
        sys.exit('HubSpot %s failed: %s' % (path, out[:300]))
    finally:
        os.unlink(f.name)


def main():
    rows = [r for r in csv.DictReader(open(sys.argv[1], encoding='utf-8'))
            if r['Email'].strip() and not r['Mobile'].startswith('(988)')]
    emails = [r['Email'].strip().lower() for r in rows]
    existing = {}
    for i in range(0, len(emails), 100):
        j = post('read', {'idProperty': 'email',
                          'properties': ['email', 'lifecyclestage', 'num_associated_deals', 'mobilephone'],
                          'inputs': [{'id': e} for e in emails[i:i + 100]]})
        for x in j.get('results', []):
            existing[x['properties']['email'].lower()] = x

    new, upd, skipped = [], [], []
    for r in rows:
        e = r['Email'].strip().lower()
        if e in existing:
            p = existing[e]['properties']
            if p.get('lifecyclestage') not in (None, '', 'lead', 'subscriber') or \
                    (p.get('num_associated_deals') or '0') != '0':
                skipped.append(e)
                continue
            props = {'hs_lead_status': 'NEW'}
            if not p.get('mobilephone'):
                props['mobilephone'] = r['Mobile']
            upd.append({'id': existing[e]['id'], 'properties': props})
            continue
        first, _, last = r['Contact'].strip().partition(' ')
        props = {'email': e, 'firstname': first, 'lastname': last, 'jobtitle': r['Title'],
                 'company': r['Business'], 'city': r['City'], 'state': r['State'],
                 'website': r['Website'], 'mobilephone': r['Mobile'],
                 'lifecyclestage': 'lead', 'hs_lead_status': 'NEW'}
        new.append({'properties': {k: v for k, v in props.items() if v}})

    made = 0
    for i in range(0, len(new), 100):
        j = post('create', {'inputs': new[i:i + 100]})
        made += len(j.get('results', []))
        for err in j.get('errors', []):
            print('  create error:', err.get('message', '')[:200])
    print('created %d of %d' % (made, len(new)))
    if upd:
        j = post('update', {'inputs': upd})
        print('existing updated: %d of %d' % (len(j.get('results', [])), len(upd)))
    print('skipped (past lead or has deal):', len(skipped))

    ok = mob = 0
    for i in range(0, len(emails), 100):
        j = post('read', {'idProperty': 'email', 'properties': ['hs_lead_status', 'mobilephone'],
                          'inputs': [{'id': e} for e in emails[i:i + 100]]})
        for x in j.get('results', []):
            ok += x['properties'].get('hs_lead_status') == 'NEW'
            mob += bool(x['properties'].get('mobilephone'))
    print('read back: %d of %d have Lead status New, %d have a mobile' % (ok, len(emails), mob))


if __name__ == '__main__':
    main()
