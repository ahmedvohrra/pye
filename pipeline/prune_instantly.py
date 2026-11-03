"""Remove from Instantly the leads the master no longer wants sent.

Suppressing a row in master_with_copy.csv stops the next export. It does
nothing to a lead already sitting in a campaign, so a contact that opted out,
turned out not to be an operator, or was found in Jegil's CRM can still be
mid-sequence and still receive touch 3 and touch 4. On 2026-10-28 eight such
leads were still sending, including a company already in HubSpot as a lead.

The same gap puts one address in two campaigns: a row whose sequence changed
after it was uploaded stays in the old campaign as well as the new one, and
the contact gets two different pitches.

Instantly will not let a lead be stopped. PATCH /api/v2/leads/{id} with
status 3 returns 200 and changes nothing, exactly as the resume attempt did.
Removing the lead from the campaign is the only thing that works, so that is
what this does. The master keeps the record either way.

Nothing is removed without --go.

  python prune_instantly.py                 # show what it would remove
  python prune_instantly.py --go            # remove it
  python prune_instantly.py --go --stopped  # also tidy already-stopped rows
"""
import argparse
import collections
import csv
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import api                                # noqa: E402
from sendable import sendable                                # noqa: E402

STATUS = {1: 'active', 2: 'paused', 3: 'stopped', -1: 'bounced'}


def call(method, path, body=None, params=None, tries=6):
    for i in range(tries):
        try:
            return api(method, path, body, params=params, timeout=40)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--go', action='store_true', help='actually remove')
    ap.add_argument('--stopped', action='store_true',
                    help='also remove leads that have already stopped')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'),
                                    encoding='utf-8-sig')))
    ready = {}
    why = {}
    for r in rows:
        e = (r.get('email') or '').strip().lower()
        if not e:
            continue
        why[e] = r.get('blocked_reason') or ''
        if sendable(r):
            ready[e] = r

    camps = (call('GET', '/api/v2/campaigns', params={'limit': 100})
             or {}).get('items') or []
    by_id = {c['id']: c['name'] for c in camps}
    # The campaign a send-ready row belongs in, so a lead sitting in any
    # other campaign is the stale copy and the one to remove.
    wanted_campaign = {}
    for e, r in ready.items():
        short = r['sequence'].split(' - ')[0]
        variant = r.get('copy_variant') or 'no-name'
        for c in camps:
            n = c['name'].replace('Pye ', '')
            if n.startswith(short + '-') and n.endswith(variant):
                wanted_campaign[e] = c['id']
                break

    seen = collections.defaultdict(list)
    for c in camps:
        start = None
        while True:
            body = {'campaign': c['id'], 'limit': 100}
            if start:
                body['starting_after'] = start
            r = call('POST', '/api/v2/leads/list', body)
            items = r.get('items') or []
            for x in items:
                seen[(x.get('email') or '').lower()].append((x, c))
            start = r.get('next_starting_after')
            if not start or not items:
                break
        print('   read %-32s %d leads so far'
              % (c['name'][:32], sum(len(v) for v in seen.values())),
              flush=True)

    drop = []
    for e, places in seen.items():
        for x, c in places:
            if e not in ready:
                drop.append((x, c, why.get(e) or 'not in master at all'))
            elif len(places) > 1 and c['id'] != wanted_campaign.get(e):
                drop.append((x, c, 'duplicate; the master puts it in %s'
                             % by_id.get(wanted_campaign.get(e), '?')))

    if not a.stopped:
        keep = [d for d in drop if d[0].get('status') != 1]
        drop = [d for d in drop if d[0].get('status') == 1]
        print('\n%d suppressed leads are already stopped or bounced and are '
              'left alone (--stopped to remove them too)' % len(keep))

    print()
    print('%-40s %-28s %-9s %s' % ('address', 'campaign', 'instantly', 'why'))
    print('-' * 140)
    for x, c, w in sorted(drop, key=lambda t: t[0].get('email') or ''):
        print('%-40s %-28s %-9s %s' % (
            (x.get('email') or '')[:40], c['name'][:28],
            STATUS.get(x.get('status'), x.get('status')), w[:58]))
    print()
    print('%d leads to remove' % len(drop))

    if not a.go:
        print('dry run. Re-run with --go to remove them.')
        return

    done = 0
    for x, c, w in drop:
        r = call('DELETE', '/api/v2/leads/' + x['id'])
        bad = isinstance(r, dict) and r.get('_error')
        print('   %-40s %s' % ((x.get('email') or '')[:40],
                               'FAILED %s' % r if bad else 'removed'))
        done += 0 if bad else 1
    print('\nremoved %d of %d' % (done, len(drop)))


if __name__ == '__main__':
    main()
