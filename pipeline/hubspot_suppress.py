"""Pull HubSpot contacts and companies, and check them against the send list.

Pye's HubSpot goes back to 2021, so it holds people who are already customers,
already in conversation, or already known. A cold "Worth digitising the
counter?" landing in one of those inboxes is not a bounce you can recover from,
so this has to run before the first send, not after.

Two kinds of overlap are checked:
  address   the same person is already in HubSpot. Suppress outright.
  domain    someone else at that company is in HubSpot. Flag for a human;
            it may be a live deal we would be cutting across, or it may be an
            unrelated contact from years ago.

Read-only. The service key carries contacts.read and companies.read and
nothing else, so this cannot alter their CRM.

Writes data/hubspot_contacts.csv and data/hubspot_overlap.csv.

  python hubspot_suppress.py
"""
import csv, os, sys, time
import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MASTER = os.path.join(ROOT, 'master_with_copy.csv')
OUT = os.path.join(ROOT, 'data', 'hubspot_contacts.csv')
OVERLAP = os.path.join(ROOT, 'data', 'hubspot_overlap.csv')
from sendable import sendable
FREEMAIL = {'gmail.com', 'yahoo.com', 'hotmail.com', 'aol.com', 'outlook.com',
            'icloud.com', 'me.com', 'comcast.net', 'msn.com', 'live.com'}


def token():
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('HUBSPOT_TOKEN='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('HUBSPOT_TOKEN missing from .env')


def pull(obj, props):
    """Every page of a CRM object, written to disk as it goes.

    Pye's HubSpot holds roughly ten thousand contacts, which is a hundred-odd
    pages and several minutes. The first version held them all in memory with
    no retry, so on 2026-09-26 a single read timeout at page 99 threw away all
    9,900 rows and produced no file at all. Now a timeout is retried, and each
    page is appended to a cache so a crash costs one page rather than the lot.
    Delete the cache file to force a fresh pull.
    """
    cache = os.path.join(ROOT, 'data', 'hubspot_%s_raw.csv' % obj)
    if os.path.exists(cache):
        rows = list(csv.DictReader(open(cache, encoding='utf-8-sig')))
        print('  %s %d from cache' % (obj, len(rows)), flush=True)
        return rows

    h = {'Authorization': 'Bearer ' + token()}

    # Resume, not just cache.
    #
    # The first fix wrote every page to a .part file so a crash could not lose
    # the lot. It could not RESUME from that file, because HubSpot pages by an
    # opaque `after` cursor rather than an offset, so there was nothing to
    # restart from. On 2026-09-27 the contacts pull died silently at 25,100
    # rows, and the next run would have re-fetched all of them.
    #
    # So the cursor is written beside the rows after every page. A restart
    # picks both up and carries on from where it stopped.
    part = cache + '.part'
    cur = cache + '.cursor'
    out, after, fails = [], None, 0
    if os.path.exists(part) and os.path.exists(cur):
        out = list(csv.DictReader(open(part, encoding='utf-8-sig')))
        after = open(cur, encoding='utf-8').read().strip() or None
        print('  %s resuming at %d rows' % (obj, len(out)), flush=True)
        fh = open(part, 'a', newline='', encoding='utf-8')
        w = csv.DictWriter(fh, fieldnames=props, extrasaction='ignore')
    else:
        fh = open(part, 'w', newline='', encoding='utf-8')
        w = csv.DictWriter(fh, fieldnames=props, extrasaction='ignore')
        w.writeheader()
    while True:
        p = {'limit': 100, 'properties': ','.join(props)}
        if after:
            p['after'] = after
        try:
            r = requests.get('https://api.hubapi.com/crm/v3/objects/' + obj,
                             headers=h, params=p, timeout=60)
        except requests.exceptions.RequestException as e:
            fails += 1
            if fails > 8:
                raise
            print('  %s retry %d after %s' % (obj, fails, type(e).__name__), flush=True)
            time.sleep(3 * fails)
            continue
        if r.status_code == 429:          # HubSpot's burst limit
            time.sleep(5)
            continue
        r.raise_for_status()
        fails = 0
        d = r.json()
        page = [x.get('properties', {}) for x in d.get('results', [])]
        out += page
        w.writerows(page)
        fh.flush()
        after = (d.get('paging') or {}).get('next', {}).get('after')
        with open(cur, 'w', encoding='utf-8') as c:
            c.write(after or '')
        print('  %s %d' % (obj, len(out)), flush=True)
        if not after:
            fh.close()
            os.replace(part, cache)
            if os.path.exists(cur):
                os.remove(cur)
            return out


def main():
    contacts = pull('contacts', ['email', 'firstname', 'lastname', 'company',
                                 'lifecyclestage', 'hs_lead_status', 'createdate'])
    companies = pull('companies', ['name', 'domain', 'lifecyclestage'])

    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['email', 'firstname', 'lastname', 'company',
                                           'lifecyclestage', 'hs_lead_status', 'createdate'],
                           extrasaction='ignore')
        w.writeheader()
        w.writerows(contacts)

    hs_emails = {(c.get('email') or '').strip().lower() for c in contacts if c.get('email')}
    hs_by_email = {(c.get('email') or '').strip().lower(): c for c in contacts if c.get('email')}
    hs_domains = {}
    for c in contacts:
        e = (c.get('email') or '').strip().lower()
        if '@' in e:
            d = e.split('@')[1]
            if d not in FREEMAIL:
                hs_domains.setdefault(d, c)
    for c in companies:
        d = (c.get('domain') or '').strip().lower()
        if d and d not in FREEMAIL:
            hs_domains.setdefault(d, c)

    rows = [r for r in csv.DictReader(open(MASTER, encoding='utf-8-sig')) if sendable(r)]

    hits = []
    for r in rows:
        e = (r.get('email') or '').strip().lower()
        d = e.split('@')[1] if '@' in e else ''
        if e in hs_emails:
            c = hs_by_email[e]
            hits.append({'kind': 'same person', 'email': e, 'restaurant': r.get('restaurant'),
                         'sequence': r.get('sequence'),
                         'hs_name': ' '.join(filter(None, [c.get('firstname'), c.get('lastname')])),
                         'hs_company': c.get('company') or '',
                         'hs_stage': c.get('lifecyclestage') or '',
                         'hs_created': (c.get('createdate') or '')[:10]})
        elif d and d in hs_domains:
            c = hs_domains[d]
            hits.append({'kind': 'same company', 'email': e, 'restaurant': r.get('restaurant'),
                         'sequence': r.get('sequence'),
                         'hs_name': ' '.join(filter(None, [c.get('firstname'), c.get('lastname')])) or c.get('name', ''),
                         'hs_company': c.get('company') or c.get('name') or '',
                         'hs_stage': c.get('lifecyclestage') or '',
                         'hs_created': (c.get('createdate') or '')[:10]})

    with open(OVERLAP, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['kind', 'email', 'restaurant', 'sequence',
                                           'hs_name', 'hs_company', 'hs_stage', 'hs_created'])
        w.writeheader()
        w.writerows(hits)

    print('\nHubSpot: %d contacts, %d companies' % (len(contacts), len(companies)))
    print('send list: %d rows' % len(rows))
    same_p = [h for h in hits if h['kind'] == 'same person']
    same_c = [h for h in hits if h['kind'] == 'same company']
    print('overlap: %d same person, %d same company -> %s'
          % (len(same_p), len(same_c), OVERLAP))
    for h in (same_p + same_c)[:10]:
        print('  %-13s %-34s %s' % (h['kind'], h['email'][:34], h['hs_company'][:30]))


if __name__ == '__main__':
    main()
