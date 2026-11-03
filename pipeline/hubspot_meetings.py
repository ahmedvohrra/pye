"""Which meetings in HubSpot came from this campaign.

Instantly can say a lead replied. It cannot say anyone booked, because the
booking happens on Jegil's HubSpot link and never touches Instantly. So the
outbound numbers have had a hole in them exactly where the result is: we
could count replies and bounces and not the one thing the campaign is for.

This closes it. Every meeting HubSpot created since the send started, the
contacts attached to it, and those addresses matched against the send list.
A match is a meeting this outreach produced. Everything else is Jegil's own
pipeline and is reported separately rather than quietly counted as ours.

The token is read-only (contacts.read, companies.read and meetings), so this
cannot change their CRM.

  python hubspot_meetings.py
  python hubspot_meetings.py --since 2026-10-01
"""
import argparse
import collections
import csv
import datetime
import io
import os
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)

# The first send went out on 2026-09-13. Anything older is pre-campaign and
# cannot be ours however well the address matches.
FIRST_SEND = '2026-09-13'


def token():
    for line in io.open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('HUBSPOT_TOKEN='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('HUBSPOT_TOKEN missing from .env')


def call(s, method, url, **kw):
    """One retry wrapper for both verbs.

    The first version wrapped GET only, and the run died on the very first
    POST when the connection dropped. The reads and the searches fail the
    same way, so they retry the same way.
    """
    for i in range(6):
        try:
            r = s.request(method, url, timeout=30, **kw)
            if r.status_code == 429:
                time.sleep(2 * (i + 1))
                continue
            return r
        except Exception:
            if i == 5:
                raise
            time.sleep(4)


def get(s, url, **kw):
    return call(s, 'GET', url, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--since', default=FIRST_SEND)
    a = ap.parse_args()
    since_ms = int(datetime.datetime.strptime(a.since, '%Y-%m-%d')
                   .replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)

    s = requests.Session()
    s.headers.update({'Authorization': 'Bearer ' + token(),
                      'Content-Type': 'application/json'})

    master = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'),
                                 encoding='utf-8-sig')):
        e = (r.get('email') or '').strip().lower()
        if e:
            master[e] = r
    print('send list: %d addresses' % len(master))

    # 1. every meeting created since the campaign started
    meetings, after = [], None
    while True:
        body = {'filterGroups': [{'filters': [
                    {'propertyName': 'hs_createdate', 'operator': 'GTE',
                     'value': str(since_ms)}]}],
                'properties': ['hs_meeting_title', 'hs_meeting_start_time',
                               'hs_meeting_outcome', 'hs_createdate'],
                'sorts': [{'propertyName': 'hs_createdate',
                           'direction': 'DESCENDING'}],
                'limit': 100}
        if after:
            body['after'] = after
        r = call(s, 'POST',
                 'https://api.hubapi.com/crm/v3/objects/meetings/search',
                 json=body)
        d = r.json()
        meetings += d.get('results') or []
        after = ((d.get('paging') or {}).get('next') or {}).get('after')
        if not after:
            break
    print('meetings since %s: %d' % (a.since, len(meetings)))

    # 2. the contacts on each one, then those contacts' addresses
    ids = set()
    per_meeting = {}
    for i, m in enumerate(meetings, 1):
        r = get(s, 'https://api.hubapi.com/crm/v4/objects/meetings/%s'
                   '/associations/contacts' % m['id'])
        got = [x['toObjectId'] for x in (r.json().get('results') or [])]
        per_meeting[m['id']] = got
        ids.update(got)
        if i % 50 == 0:
            print('  %d/%d meetings read' % (i, len(meetings)), flush=True)

    email_of = {}
    ids = list(ids)
    for i in range(0, len(ids), 100):
        r = call(s, 'POST',
                 'https://api.hubapi.com/crm/v3/objects/contacts/batch/read',
                 json={'properties': ['email', 'firstname', 'lastname',
                                      'company'],
                       'inputs': [{'id': str(x)} for x in ids[i:i + 100]]})
        for c in r.json().get('results') or []:
            email_of[c['id']] = c.get('properties') or {}
    print('contacts on those meetings: %d' % len(email_of))

    # 3. the join. Address first, then domain: someone can book from a
    # different inbox than the one we mailed, and at that point the booking
    # is still ours even though the addresses do not match.
    # gmail.com is not a company. Without this the domain fallback matched
    # every @gmail booking against dip1micro@gmail.com and reported 17
    # "same company" hits that shared nothing but a free mail provider.
    FREE = {'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
            'icloud.com', 'aol.com', 'me.com', 'live.com', 'msn.com',
            'comcast.net', 'att.net', 'verizon.net', 'sbcglobal.net',
            'bellsouth.net', 'protonmail.com', 'proton.me', 'ymail.com'}
    by_domain = {}
    for e, r in master.items():
        if '@' in e and e.split('@')[1] not in FREE:
            by_domain.setdefault(e.split('@')[1], r)

    ours, theirs, maybe = [], 0, []
    for m in meetings:
        hit = None
        for cid in per_meeting.get(m['id'], []):
            p = email_of.get(str(cid)) or {}
            e = (p.get('email') or '').strip().lower()
            if e in master:
                hit = (e, p)
                break
            dom = e.split('@')[1] if '@' in e else ''
            if dom and dom in by_domain and dom not in FREE:
                maybe.append((m, e, by_domain[dom]))
        if hit:
            ours.append((m, hit))
        else:
            theirs += 1

    print()
    print('every contact on those meetings, for the eye test:')
    seen = set()
    for m in meetings:
        for cid in per_meeting.get(m['id'], []):
            p = email_of.get(str(cid)) or {}
            e = (p.get('email') or '').strip().lower()
            if e in seen:
                continue
            seen.add(e)
            print('   %-36s %-26s %s' % (
                e[:36], (p.get('company') or '')[:26],
                (m['properties'].get('hs_meeting_title') or '')[:30]))
    if maybe:
        print()
        print('SAME COMPANY, DIFFERENT INBOX (worth a look): %d' % len(maybe))
        for m, e, row in maybe:
            print('   %-34s we mailed %-30s %s' % (
                e[:34], (row.get('email') or '')[:30], row.get('source')))

    print()
    print('=' * 78)
    print('MEETINGS FROM THIS CAMPAIGN: %d   (other HubSpot meetings: %d)'
          % (len(ours), theirs))
    print('=' * 78)
    by_source = collections.Counter()
    for m, (e, p) in ours:
        row = master[e]
        by_source[row.get('source') or '?'] += 1
        pr = m['properties']
        print('%s  %-34s %-30s %s' % (
            (pr.get('hs_meeting_start_time') or '')[:16],
            (pr.get('hs_meeting_title') or '')[:34], e[:30],
            row.get('source')))
    if by_source:
        print()
        print('by source:', dict(by_source))


if __name__ == '__main__':
    main()
