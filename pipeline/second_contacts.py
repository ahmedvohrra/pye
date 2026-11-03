"""Release the second contact at a business whose first contact went quiet.

Only one person per business is mailed, so nobody receives two pitches for
the same restaurant from two of our mailboxes. That rule holds 430 rows whose
only problem is that somebody else was picked first.

A held row becomes fair game when the first contact has had all four touches
and never answered. Not before: while the first is still mid-sequence, mailing
the second means one company getting two of our emails in the same week, which
is the thing the rule exists to stop. And not at all if anyone at that business
replied, whatever they said.

The three states are read from Instantly rather than guessed, because
"finished" is a fact about what was actually sent.

  python second_contacts.py                     # count them, write the list
  python second_contacts.py --release           # clear the block on verified ones
"""
import argparse
import collections
import csv
import io
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import api                                # noqa: E402
from sendable import sendable                                # noqa: E402

MASTER = os.path.join(ROOT, 'master_with_copy.csv')
OUT = os.path.join(ROOT, 'build', 'second-contacts-ready.csv')
RULE = 'one contact per business'


def call(m, p, b=None, q=None, tries=6):
    for i in range(tries):
        try:
            return api(m, p, b, params=q, timeout=40)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(4)


def pull(campaigns, f):
    out = {}
    for c in campaigns:
        start = None
        while True:
            b = {'campaign': c['id'], 'limit': 100, 'filter': f}
            if start:
                b['starting_after'] = start
            r = call('POST', '/api/v2/leads/list', b)
            it = r.get('items') or []
            for x in it:
                out[(x.get('email') or '').lower()] = x
            start = r.get('next_starting_after')
            if not start or not it:
                break
    return out


def biz(r):
    # The domain is the business. Where there is none, the brand plus town,
    # because two Dunkin' franchisees in different towns are two businesses.
    return ((r.get('domain') or '').strip().lower()
            or '%s|%s' % ((r.get('restaurant') or '').strip().lower(),
                          (r.get('city') or '').strip().lower()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--release', action='store_true',
                    help='clear the block on the ones MillionVerifier passed')
    a = ap.parse_args()

    rows = list(csv.DictReader(io.open(MASTER, encoding='utf-8-sig')))
    cs = (call('GET', '/api/v2/campaigns', q={'limit': 100})
          or {}).get('items') or []
    done = pull(cs, 'FILTER_VAL_COMPLETED')
    rep = pull(cs, 'FILTER_VAL_REPLIED')
    bounced = pull(cs, 'FILTER_VAL_BOUNCED')
    print('finished all four touches: %d   replied: %d   bounced: %d'
          % (len(done), len(rep), len(bounced)))

    held = []
    for r in rows:
        parts = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
                 if x.strip()]
        rest = [p for p in parts if p not in (RULE, 'not verified')]
        if RULE in parts and not rest:
            held.append(r)

    at = collections.defaultdict(list)
    for r in rows:
        e = r['email'].lower()
        if sendable(r) or e in done or e in rep or e in bounced:
            at[biz(r)].append(r)

    ready, state = [], collections.Counter()
    for r in held:
        peers = [p for p in at.get(biz(r), [])
                 if p['email'].lower() != r['email'].lower()]
        if not peers:
            state['no live first contact'] += 1
            continue
        if any(p['email'].lower() in rep for p in peers):
            state['someone there replied, left alone'] += 1
            continue
        finished = [p for p in peers
                    if p['email'].lower() in done or p['email'].lower() in bounced]
        if len(finished) == len(peers):
            ready.append(r)
        else:
            state['first contact still being emailed'] += 1

    print()
    print('held by the rule: %d' % len(held))
    print('   ready to release: %d' % len(ready))
    for k, v in state.most_common():
        print('   %-34s %d' % (k, v))

    ver = collections.Counter(r.get('verified_status') or '(never run)'
                              for r in ready)
    print()
    print('verification of the ready ones:')
    for k, v in ver.most_common():
        print('   %-14s %d' % (k, v))

    with io.open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['email', 'restaurant', 'city', 'state', 'sequence',
                    'source', 'verified_status'])
        for r in sorted(ready, key=lambda x: x['email']):
            w.writerow([r['email'], r.get('restaurant'), r.get('city'),
                        r.get('state'), r.get('sequence'), r.get('source'),
                        r.get('verified_status')])
    print()
    print('%d rows -> %s' % (len(ready), OUT))

    if not a.release:
        print('\nNext: python verify_emails.py --list %s' % OUT)
        print('then re-run this with --release.')
        return

    # Only 'ok' is released. catch_all keeps its own hold, which is a separate
    # decision with its own batch plan, and unknown or invalid never send.
    free = {r['email'].lower() for r in ready
            if (r.get('verified_status') or '') == 'ok'}
    held_back = len(ready) - len(free)
    n = 0
    for r in rows:
        if r['email'].lower() not in free:
            continue
        parts = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
                 if x.strip() and x.strip() != RULE]
        r['blocked_reason'] = '; '.join(parts)
        r['mailable'] = 'yes' if not parts else 'no'
        n += 1
    with io.open(MASTER, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print('released %d verified rows, %d still unverified or not ok'
          % (n, held_back))
    print('send-ready is now %d' % sum(1 for r in rows if sendable(r)))


if __name__ == '__main__':
    main()
