"""Clear the one-per-business hold on an exact list of verified addresses.

second_contacts.py decides who may be released by asking Instantly whether
every peer at the business has finished its four touches. That question gives
a different answer once the second contact is itself uploaded: it becomes a
peer that has not finished, so the business stops qualifying and the script
reports far fewer ready rows than it did the first time. Re-running it after
an upload therefore silently un-releases people who are already being mailed.

Every rebuild of the master puts the hold back, because dedupe_business
re-picks one contact per business from scratch and knows nothing about what
has already been sent. So the release has to be replayable from the list that
was actually uploaded, not recomputed.

  python release_from_list.py build/second-contacts-ready.csv
  python release_from_list.py build/second-contacts-ready.csv --go

Only rows whose verified_status is 'ok' in the list are released, matching
second_contacts.py. Anything else in the list is reported and left held.
"""
import argparse
import csv
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

MASTER = os.path.join(ROOT, 'master_with_copy.csv')
RULE = 'one contact per business'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('list', help='CSV with email and verified_status columns')
    ap.add_argument('--go', action='store_true', help='write the master')
    a = ap.parse_args()

    path = a.list if os.path.isabs(a.list) else os.path.join(ROOT, a.list)
    want = list(csv.DictReader(io.open(path, encoding='utf-8-sig')))
    free = {(r.get('email') or '').strip().lower() for r in want
            if (r.get('verified_status') or '').strip() == 'ok'}
    skipped = len(want) - len(free)

    rows = list(csv.DictReader(io.open(MASTER, encoding='utf-8-sig')))
    before = sum(1 for r in rows if sendable(r))

    seen, cleared, already = set(), 0, 0
    for r in rows:
        e = (r.get('email') or '').strip().lower()
        if e not in free:
            continue
        seen.add(e)
        parts = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
                 if x.strip() and x.strip() != RULE]
        if (r.get('blocked_reason') or '') == '; '.join(parts):
            already += 1
            continue
        r['blocked_reason'] = '; '.join(parts)
        r['mailable'] = 'yes' if not parts else 'no'
        cleared += 1

    missing = sorted(free - seen)
    after = sum(1 for r in rows if sendable(r))

    print('%d in the list, %d verified ok, %d not ok and left held'
          % (len(want), len(free), skipped))
    print('%d had the hold and were cleared, %d already clear'
          % (cleared, already))
    if missing:
        print('%d not found in the master:' % len(missing))
        for e in missing[:20]:
            print('   ', e)
    print('send-ready %d -> %d' % (before, after))

    if not a.go:
        print('\nreport only. Re-run with --go to write it.')
        return
    with io.open(MASTER, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print('wrote %s' % MASTER)


if __name__ == '__main__':
    main()
