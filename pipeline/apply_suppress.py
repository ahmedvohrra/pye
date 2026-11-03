"""Apply data/suppress.csv to master_with_copy.csv without a full rebuild.

build_master reads suppress.csv, so a rebuild applies it. The problem is
that a rebuild is not idempotent: dedupe_business picks one contact per
business and the pick is not stable, so every rebuild swaps some addresses.
The 2026-10-29 rebuild dropped 48 and raised 51, and five of the new ones
were junk nobody had read, including skytabshift.com, the POS vendor's own
inbox. Rebuilding to suppress five addresses would surface another fifty.

So this does the one thing that was wanted: write the block onto the rows
that suppress.csv names, and leave every other row alone.

  python apply_suppress.py            # report
  python apply_suppress.py --go       # write it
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
SUPPRESS = os.path.join(ROOT, 'data', 'suppress.csv')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--go', action='store_true', help='write the file')
    args = ap.parse_args()

    reasons = {}
    for r in csv.DictReader(io.open(SUPPRESS, encoding='utf-8-sig')):
        e = (r.get('email') or '').strip().lower()
        if e:
            reasons[e] = (r.get('reason') or 'suppressed').strip()
    print('%d addresses in suppress.csv' % len(reasons))

    rows = list(csv.DictReader(io.open(MASTER, encoding='utf-8-sig')))
    before = sum(1 for r in rows if sendable(r))

    hit, already, absent = [], 0, 0
    seen = set()
    for r in rows:
        e = (r.get('email') or '').strip().lower()
        if e not in reasons:
            continue
        seen.add(e)
        note = 'suppressed: %s' % reasons[e]
        parts = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
                 if x.strip()]
        if note in parts:
            already += 1
            continue
        parts.append(note)
        r['blocked_reason'] = '; '.join(parts)
        # mailable mirrors blocked_reason wherever the column exists.
        if 'mailable' in r:
            r['mailable'] = 'no'
        hit.append((r.get('email'), r.get('restaurant'), note))
    absent = len(set(reasons) - seen)

    print('%d rows newly blocked, %d already carried it, %d not in the list'
          % (len(hit), already, absent))
    for e, name, note in hit:
        print('   %-36s %-28s %s' % ((e or '')[:36], (name or '')[:28], note))

    if not args.go:
        print()
        print('report only. Re-run with --go to write it.')
        return
    if not hit:
        print('nothing to write')
        return

    with io.open(MASTER, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    after = sum(1 for r in rows if sendable(r))
    print()
    print('send-ready %d -> %d' % (before, after))


if __name__ == '__main__':
    main()
