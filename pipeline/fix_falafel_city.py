"""Strip another restaurant's facts off the Falafel City row.

falafelcitysf@gmail.com is a live warm thread: they asked about fees and
contracts on 2026-10-28, we answered, and a follow-up is due. The row
behind that thread describes three different businesses.

  website         fcorner.com, which is Falafel Corner in Sacramento
  units_evidence  eighteen Sacramento and Stockton addresses, all theirs
  signal          "runs 18 locations", theirs as well
  pos_evidence    order.online/store/chopped-nyc-a, which is Chopped NYC

The lead is Falafel City in San Francisco and none of it belongs to them.
The address was harvested from a listing page that carried a third party's
details, the same fault that put a tourism board's event calendar under
"Azteca Grill".

The thread survived only because touch 1 said "several locations" and the
reply we sent kept the number out. A follow-up written by anyone reading
this row would say eighteen, to a business that has one.

The row is already blocked, so this changes nothing about sending. It
removes the claims so they cannot be picked up by hand, and leaves a note
saying why the fields are empty.

  python fix_falafel_city.py          # report
  python fix_falafel_city.py --go     # write it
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
TARGET = 'falafelcitysf@gmail.com'
WRONG = ('website', 'units_evidence', 'units_seen', 'unit_count', 'signal',
         'pos_vendor', 'pos_confidence', 'pos_evidence')
NOTE = ('fields cleared 2026-11-02: website, unit count, location list and '
        'POS evidence all belonged to other businesses (Falafel Corner, '
        'Sacramento and Chopped NYC). Nothing here was ever verified for '
        'Falafel City San Francisco. Do not state a location count to this '
        'lead.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--go', action='store_true')
    a = ap.parse_args()

    rows = list(csv.DictReader(io.open(MASTER, encoding='utf-8-sig')))
    before = sum(1 for r in rows if sendable(r))
    hit = None
    for r in rows:
        if (r.get('email') or '').strip().lower() != TARGET:
            continue
        hit = r
        print('before:')
        for f in WRONG:
            print('   %-16s %s' % (f, (r.get(f) or '')[:72]))
        for f in WRONG:
            if f in r:
                r[f] = ''
        n = (r.get('note') or '').strip()
        r['note'] = (n + ' | ' if n else '') + NOTE
        if 'note_status' in r:
            r['note_status'] = 'corrected'

    if not hit:
        print('%s is not in the master' % TARGET)
        return
    print()
    print('after: those eight fields are empty and the note records why')

    if not a.go:
        print()
        print('report only. Re-run with --go to write it.')
        return
    with io.open(MASTER, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    after = sum(1 for r in rows if sendable(r))
    print('send-ready %d -> %d  (the row was already blocked)'
          % (before, after))


if __name__ == '__main__':
    main()
