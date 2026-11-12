"""Upload only the leads Instantly does not already hold.

The bulk uploader inserts every row of every export. That is right for a
first load and wrong afterwards: re-running it against campaigns that are
already populated risks a second lead record for someone who has already
been mailed, and a fresh record has no history, so it would start again at
touch 1. Somebody who already read our first email would receive it twice.

This reads back what each campaign holds and inserts only the difference, so
it cannot duplicate anyone no matter how often it is run. Use it after a
rebuild changes the send list.

  python upload_missing.py             report what it would add
  python upload_missing.py --apply     add them

Variables go through `custom_variables`, the path proven by the live tests.
They read back as null on the lead object and actually live under `payload`,
which looked like a failure the first time and is not one.
"""
import argparse
import csv
import glob
import io
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import api, paged                         # noqa: E402

OUT = os.path.join(ROOT, 'build', 'instantly')
# the columns that are core fields, not merge variables
SKIP = {'Email', 'First Name', 'Last Name', 'Company Name', 'State'}


def call(method, path, body=None, tries=5):
    for i in range(tries):
        try:
            return api(method, path, body)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def held(cid):
    """Every address already in this campaign."""
    out, start = set(), None
    while True:
        body = {'campaign': cid, 'limit': 100}
        if start:
            body['starting_after'] = start
        r = call('POST', '/api/v2/leads/list', body)
        items = r.get('items') or []
        for it in items:
            out.add((it.get('email') or '').lower())
        start = r.get('next_starting_after')
        if not start or not items:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--only', default='',
                    help='only export files whose name starts with this, e.g. SO-')
    ap.add_argument('--emails', default='',
                    help='file of addresses; only these are added')
    a = ap.parse_args()
    only_emails = None
    if a.emails:
        only_emails = {l.strip().lower() for l in open(a.emails, encoding='utf-8') if l.strip()}

    campaigns = {}
    for _ in range(4):
        try:
            campaigns = {c['name']: c for c in paged('/api/v2/campaigns')}
            break
        except Exception:
            time.sleep(5)
    if not campaigns:
        sys.exit('could not list campaigns')

    grand_add = 0
    for path in sorted(glob.glob(os.path.join(OUT, '*_leads.csv'))):
        short = os.path.basename(path).replace('_leads.csv', '')
        if a.only and not short.startswith(a.only):
            continue
        name = 'Pye ' + short.replace('_', ' ')
        if not name.startswith('Pye '):
            sys.exit('refusing a campaign name outside the Pye set: %r' % name)
        if name not in campaigns:
            sys.exit('no campaign in Instantly called %r' % name)
        cid = campaigns[name]['id']

        with io.open(path, encoding='utf-8-sig') as fh:
            rows = list(csv.DictReader(fh))
        there = held(cid)
        add = [r for r in rows if r['Email'].lower() not in there]
        if only_emails is not None:
            add = [r for r in add if r['Email'].lower() in only_emails]
        print('%-34s export %4d   in Instantly %4d   to add %3d'
              % (name, len(rows), len(there), len(add)), flush=True)
        for r in add[:8]:
            print('      + %s' % r['Email'], flush=True)
        if len(add) > 8:
            print('      ... and %d more' % (len(add) - 8), flush=True)
        grand_add += len(add)

        if not a.apply or not add:
            continue
        ok = fail = 0
        for r in add:
            cv = {k: v for k, v in r.items() if k not in SKIP and v}
            body = {'campaign': cid, 'email': r['Email'],
                    'company_name': r.get('Company Name') or '',
                    'custom_variables': cv}
            if (r.get('First Name') or '').strip():
                body['first_name'] = r['First Name']
            if (r.get('Last Name') or '').strip():
                body['last_name'] = r['Last Name']
            try:
                res = call('POST', '/api/v2/leads', body)
                if isinstance(res, dict) and res.get('id'):
                    ok += 1
                else:
                    fail += 1
                    print('   no id back for %s: %s'
                          % (r['Email'], str(res)[:90]), flush=True)
            except Exception as e:
                fail += 1
                print('   FAILED %s: %s'
                      % (r['Email'], type(e).__name__), flush=True)
        print('   added %d, failed %d' % (ok, fail), flush=True)

    print(flush=True)
    if not a.apply:
        print('%d lead(s) would be added. pass --apply to do it.' % grand_add)
    else:
        print('%d lead(s) were missing and have been added.' % grand_add)


if __name__ == '__main__':
    main()
