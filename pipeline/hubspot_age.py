"""Let quiet HubSpot leads back in: the 6-month rule (Ahmed, 2026-11-05).

The HubSpot block (build_master 4q) stopped every address already in Jegil's
CRM. Most of those are not live relationships: of 955 checked on 2026-11-05,
948 sat at lifecycle stage `lead`, none had ever replied, and 760 had not been
touched for over a year. Blocking them all cost about 127 send-ready rows.

Ahmed's rule: a HubSpot contact may be mailed when it is

  - at lifecycle stage lead or subscriber (or blank), and
  - has no associated deal, and
  - has had no activity for QUIET_DAYS: created, notes, sales activity, a
    HubSpot email sent or a reply received, whichever is latest.

Anything at sqlstage, opportunity, customer, or with a deal stays blocked
however old it is: that is a relationship, not a list entry.

The verdicts live in data/hubspot_activity.csv so the rule survives a rebuild
without a HubSpot call. build_master and hubspot_recheck read it through
`quiet()`. Refresh it after a HubSpot pull, because "quiet" decays: a contact
Jegil emails tomorrow is no longer quiet.

  python hubspot_age.py --refresh      # re-read every HubSpot match (read only)
  python hubspot_age.py                # report what the rule would release
  python hubspot_age.py --apply        # lift the block on quiet rows in the master
"""
import argparse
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
from sendable import sendable                                # noqa: E402

MASTER = os.path.join(ROOT, 'master_with_copy.csv')
OVERLAP = os.path.join(ROOT, 'data', 'hubspot_overlap.csv')
ACTIVITY = os.path.join(ROOT, 'data', 'hubspot_activity.csv')
BLOCK = 'already in HubSpot'
QUIET_DAYS = 183
OPEN_STAGES = {'', 'lead', 'subscriber'}
TOUCH = ('createdate', 'notes_last_updated', 'hs_last_sales_activity_timestamp',
         'hs_email_last_send_date', 'hs_email_last_reply_date')
PROPS = ['email', 'lifecyclestage', 'num_associated_deals'] + list(TOUCH)
COLS = ['email', 'lifecyclestage', 'deals', 'last_touch', 'checked_on']


def load_activity():
    if not os.path.exists(ACTIVITY):
        return {}
    return {r['email'].strip().lower(): r
            for r in csv.DictReader(io.open(ACTIVITY, encoding='utf-8-sig'))}


def quiet(email, activity, today=None):
    """True when Ahmed's rule lets this HubSpot contact be mailed."""
    r = activity.get((email or '').strip().lower())
    if not r or not r.get('last_touch'):
        return False
    if (r.get('lifecyclestage') or '') not in OPEN_STAGES:
        return False
    if (r.get('deals') or '0') not in ('', '0'):
        return False
    today = today or datetime.date.today()
    last = datetime.date.fromisoformat(r['last_touch'][:10])
    return (today - last).days >= QUIET_DAYS


def token():
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('HUBSPOT_TOKEN='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('HUBSPOT_TOKEN missing from .env')


def refresh(emails):
    """Batch-read the contacts by email, 100 a call. Read only."""
    h = {'Authorization': 'Bearer ' + token()}
    today = datetime.date.today().isoformat()
    out = {}
    emails = sorted(emails)
    for i in range(0, len(emails), 100):
        chunk = emails[i:i + 100]
        r = None
        for attempt in range(6):
            try:
                r = requests.post(
                    'https://api.hubapi.com/crm/v3/objects/contacts/batch/read',
                    headers=h, timeout=60,
                    json={'idProperty': 'email', 'properties': PROPS,
                          'inputs': [{'id': e} for e in chunk]})
            except requests.RequestException:
                time.sleep(5 + attempt * 5)
                continue
            if r.status_code == 429:
                time.sleep(5 + attempt * 5)
                continue
            break
        if r is None or r.status_code not in (200, 207):
            sys.exit('HubSpot batch %d failed: %s' % (i // 100 + 1,
                                                       r and r.text[:150]))
        for res in r.json().get('results', []):
            p = res.get('properties', {})
            dates = [p[k][:10] for k in TOUCH if p.get(k)]
            out[(p.get('email') or '').lower()] = {
                'email': (p.get('email') or '').lower(),
                'lifecyclestage': p.get('lifecyclestage') or '',
                'deals': p.get('num_associated_deals') or '0',
                'last_touch': max(dates) if dates else '',
                'checked_on': today}
        print('  batch %d: %d found' % (i // 100 + 1, len(out)), flush=True)
    with io.open(ACTIVITY, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(sorted(out.values(), key=lambda r: r['email']))
    print('wrote %d contacts -> %s' % (len(out), ACTIVITY))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--refresh', action='store_true')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()

    rows = list(csv.DictReader(io.open(MASTER, encoding='utf-8-sig')))
    if a.refresh:
        want = {r['email'].strip().lower() for r in rows
                if BLOCK in (r.get('blocked_reason') or '')}
        if os.path.exists(OVERLAP):
            want |= {(r.get('email') or '').strip().lower()
                     for r in csv.DictReader(io.open(OVERLAP, encoding='utf-8-sig'))
                     if r.get('kind') == 'same person'}
        want.discard('')
        print('%d HubSpot matches to re-read' % len(want))
        refresh(want)

    act = load_activity()
    before = sum(1 for r in rows if sendable(r))
    lifted = []
    for r in rows:
        if BLOCK not in (r.get('blocked_reason') or ''):
            continue
        if not quiet(r['email'], act):
            continue
        cur = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
               if x.strip() and x.strip() != BLOCK]
        r['blocked_reason'] = '; '.join(cur)
        r['crm_status'] = 'in HubSpot, quiet %d+ days' % QUIET_DAYS
        if 'mailable' in r:
            r['mailable'] = 'yes' if not cur else 'no'
        lifted.append(r)
    after = sum(1 for r in rows if sendable(r))
    print('%d HubSpot-blocked rows are quiet; send-ready %d -> %d'
          % (len(lifted), before, after))
    if not a.apply:
        print('report only. Re-run with --apply to write it.')
        return
    with io.open(MASTER, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print('wrote %s' % MASTER)


if __name__ == '__main__':
    main()
