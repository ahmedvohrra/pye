"""Release a batch of held catch-all addresses, split by source.

A catch-all domain accepts mail for every address at it, so a verifier cannot
tell a live mailbox from a dead one. 568 of these were found and held on
2026-10-14 rather than dropped, because most of them are real people.

They are released in batches and the bounce rate is read per source, because
the first live send found the bounces were not spread evenly: 3 of 16 from
the Littrell list (19%) and 0 of 8 from our own website scrape. Littrell goes
last for that reason, and osm_discovery, fdd and pos_directory have never
been tested at all, so a batch that leaves them out learns nothing.

The release has to survive a rebuild. build_master.py holds every catch-all
row, so the first 99 were released by editing master_with_copy.csv directly
and the next rebuild would have put them back. This writes the decision to
data/catch_all_released.csv, which build_master reads, and then applies it to
master_with_copy.csv so no rebuild is needed today either.

  python release_catch_all.py --n 150          # show the batch
  python release_catch_all.py --n 150 --go     # release it
  python release_catch_all.py --n 30 --source littrell --go
                                               # one source only (2026-11-05,
                                               # Ahmed: a 30-row Littrell test)
"""
import argparse
import collections
import csv
import datetime
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

MASTER = os.path.join(ROOT, 'master_with_copy.csv')
RELEASED = os.path.join(ROOT, 'data', 'catch_all_released.csv')
HOLD = 'held pending reputation'

# Untested sources first, so each batch buys a number we do not have yet.
# Littrell is last on measured evidence, not a hunch.
ORDER = ['our_scrape', 'osm_discovery', 'leads_finder', 'liquor_licence', 'fdd', 'pos_directory', 'pos_storefront', 'sd_permits', 'prospeo',
         'apollo_skytab', 'littrell']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=150)
    ap.add_argument('--go', action='store_true')
    ap.add_argument('--source', default='',
                    help='release from this one source only (littrell included)')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(MASTER, encoding='utf-8-sig')))
    held = [r for r in rows
            if (r.get('verified_status') or '') == 'catch_all'
            and HOLD in (r.get('blocked_reason') or '')]
    if a.source:
        # a single-source batch is a measurement, so spend it only on rows the
        # hold is the last thing stopping: a row that stays blocked for another
        # reason after release would never be sent and would measure nothing
        def freed_ok(r):
            rest = '; '.join(x for x in (r.get('blocked_reason') or '').split(';')
                             if HOLD not in x)
            return sendable(dict(r, blocked_reason=rest))
        held = [r for r in held if r.get('source') == a.source and freed_ok(r)]
    by_src = collections.defaultdict(list)
    for r in held:
        by_src[r.get('source') or '?'].append(r)
    for v in by_src.values():
        v.sort(key=lambda r: r['email'])

    # Round-robin down ORDER so every untested source gets a share of the
    # batch instead of the first source filling it.
    pick, i = [], 0
    while len(pick) < a.n:
        took = False
        for s in ORDER:
            if s == 'littrell' and a.source != 'littrell':
                continue            # measured 19%; it goes in a later batch
            if i < len(by_src.get(s, [])):
                pick.append(by_src[s][i])
                took = True
                if len(pick) == a.n:
                    break
        if not took:
            break
        i += 1

    print('held: %d catch-all rows' % len(held))
    for s in ORDER:
        n = len(by_src.get(s, []))
        got = sum(1 for r in pick if r.get('source') == s)
        print('   %-16s held %4d   releasing %d%s'
              % (s, n, got, '   (measured 19% bounce, held back)'
                 if s == 'littrell' else ''))
    print()
    print('releasing %d' % len(pick))
    if not a.go:
        print('dry run. Re-run with --go.')
        return

    today = datetime.date.today().isoformat()
    new = os.path.exists(RELEASED)
    with io.open(RELEASED, 'a', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        if not new:
            w.writerow(['email', 'source', 'released_on', 'batch'])
        for r in pick:
            w.writerow([r['email'], r.get('source'), today, 'n=%d' % len(pick)])

    freed = set(r['email'].lower() for r in pick)
    out = 0
    for r in rows:
        if r['email'].lower() not in freed:
            continue
        kept = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
                if x.strip() and HOLD not in x]
        r['blocked_reason'] = '; '.join(kept)
        r['mailable'] = 'yes' if not kept else 'no'
        out += 1
    with io.open(MASTER, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    now = [r for r in rows if sendable(r)]
    print('released %d rows; send-ready is now %d' % (out, len(now)))
    print('recorded in %s' % RELEASED)
    print('next: python export_instantly.py, then upload the new rows')


if __name__ == '__main__':
    main()
