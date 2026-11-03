"""What each lead source is actually producing, read from Instantly.

Separate campaigns are the obvious way to compare sources, and the wrong one:
a source with 27 leads would need its own campaign to be measured, and 27
leads never reach a readable reply rate. Worse, a new campaign changes the
sending pattern as well as the source, so a difference in replies could be
either.

Every row already carries where it came from. So the comparison is a join,
not a campaign: take what Instantly knows about each address, look the
address up in the master, and group by `source`. Nothing is sent differently
and no source needs a minimum size to appear.

Bounce is readable first, on touch 1. Replies need touch 3 and 4, which is
where the booking link sits, so read the reply columns only once the
`touched 3+` share is high enough to mean something.

  python source_report.py
  python source_report.py --by sequence     # same table, grouped differently
"""
import argparse
import collections
import csv
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api                                # noqa: E402
from sendable import sendable                                # noqa: E402

ROOT = os.path.join(HERE, '..')


def call(method, path, body=None, params=None, tries=8):
    for i in range(tries):
        try:
            return api(method, path, body, params=params, timeout=30)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(4)


def instantly_leads():
    """Every lead Instantly holds, keyed on address."""
    out = {}
    camps = call('GET', '/api/v2/campaigns', params={'limit': 100}).get('items', [])
    for c in camps:
        start = None
        while True:
            body = {'campaign': c['id'], 'limit': 100}
            if start:
                body['starting_after'] = start
            r = call('POST', '/api/v2/leads/list', body)
            items = r.get('items') or []
            for x in items:
                out[(x.get('email') or '').lower()] = x
            start = r.get('next_starting_after')
            if not start or not items:
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--by', default='source',
                    help='master column to group on (source, sequence, state)')
    a = ap.parse_args()

    rows = list(csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig')))
    master = {(r.get('email') or '').lower(): r for r in rows}
    live = instantly_leads()

    g = collections.defaultdict(collections.Counter)
    for email, lead in live.items():
        r = master.get(email)
        key = (r or {}).get(a.by) or '(not in master)'
        s = g[key]
        s['loaded'] += 1
        # status 3 is a lead Instantly has stopped, which is what a reply
        # does. -1 is a hard bounce.
        if lead.get('status') == -1:
            s['bounced'] += 1
        if lead.get('email_reply_count'):
            s['replied'] += 1
        if lead.get('lt_interest_status') == 1:
            s['interested'] += 1
        step = ((lead.get('status_summary') or {}).get('lastStep') or {}).get('stepID')
        if step:
            s['contacted'] += 1
            # '0_2_0' is touch 3, the first email carrying the booking link.
            if step.split('_')[1] not in ('0', '1'):
                s['touched3'] += 1

    ready = collections.Counter((r.get(a.by) or '?') for r in rows if sendable(r))

    print('%-16s %7s %7s %9s %8s %8s %7s %9s' % (
        a.by, 'ready', 'loaded', 'contacted', 'touch3+', 'bounced', 'replies',
        'interested'))
    print('-' * 80)
    for key, s in sorted(g.items(), key=lambda kv: -kv[1]['loaded']):
        br = (100.0 * s['bounced'] / s['loaded']) if s['loaded'] else 0
        print('%-16s %7d %7d %9d %8d %8s %7d %9d' % (
            key[:16], ready.get(key, 0), s['loaded'], s['contacted'],
            s['touched3'], '%d (%.1f%%)' % (s['bounced'], br), s['replied'],
            s['interested']))
    print('-' * 80)
    t = collections.Counter()
    for s in g.values():
        t.update(s)
    print('%-16s %7d %7d %9d %8d %8d %7d %9d' % (
        'TOTAL', sum(ready.values()), t['loaded'], t['contacted'],
        t['touched3'], t['bounced'], t['replied'], t['interested']))
    if t['loaded'] and t['touched3'] * 4 < t['loaded']:
        print('\nUnder a quarter have reached touch 3, where the booking link '
              'is.\nBounce is readable now; replies are not.')


if __name__ == '__main__':
    main()
