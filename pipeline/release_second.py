"""Release a verified second contact without a full rebuild.

A business normally gets one contact. The exception Ahmed set on
2026-10-31 is that a second person is only worth writing to once the first
has had all four touches, so the two are never in the same inbox in the
same week. A second case does not fit that rule at all: where the first
contact failed verification or is the wrong inbox, it will never reach four
touches, and the second contact is a replacement rather than a duplicate.

Both cases end up here. The rule is applied in build/verify_A.csv and
build/verify_C2.csv, which name the addresses already checked against
build/instantly_state.json; this script only writes the result of that
decision onto the master.

Not a rebuild, for the reason apply_suppress.py exists: dedupe_business
picks one contact per business and the pick is not stable, so a rebuild to
release thirty addresses would quietly swap fifty others. The 2026-10-29
rebuild dropped 48 and raised 51, five of them junk nobody had read.

  python release_second.py                  # report
  python release_second.py --go             # write it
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
VERIFIED = os.path.join(ROOT, 'data', 'verified.csv')
SLICES = [os.path.join(ROOT, 'build', 'verify_A.csv'),
          os.path.join(ROOT, 'build', 'verify_C2.csv')]
HOLD = 'one contact per business'
# Verified good and still wrong. Both came out of FDD Item 20 with the
# signal 'transfers', and both are the franchisor's own corporate inbox
# rather than a franchisee: The Melting Pot and Long John Silver's are the
# brands, not operators of them. It is the same parse fault that put
# legalnotices@leduffamerica.com and franchiseinfo@thelostcajun.com in
# suppress.csv. A verdict of 'ok' only says the mailbox exists.
NOT_AN_OPERATOR = {
    'training@meltingpot.com': 'The Melting Pot franchisor, training inbox',
    'ljshd@ljsilvers.com': "Long John Silver's franchisor corporate inbox",
}
CATCHALL = ('held pending reputation: catch-all, to be sent later in '
            'source order')


def load(p):
    return list(csv.DictReader(io.open(p, encoding='utf-8-sig')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--go', action='store_true', help='write the file')
    args = ap.parse_args()

    want = set()
    for p in SLICES:
        want |= {(r.get('email') or '').strip().lower() for r in load(p)}
    print('%d addresses named by the slices' % len(want))

    # last verdict wins: the file is appended to, so a re-check sits later
    verdict = {}
    for r in load(VERIFIED):
        e = (r.get('email') or '').strip().lower()
        if e in want:
            verdict[e] = (r.get('result') or '').strip()
    print('%d of them have a verdict' % len(verdict))

    # A catch-all that release_catch_all.py already let out must not be held
    # again here. Without this, fishcitygrill.com went back on hold on
    # 2026-11-05 a day after it was uploaded, and prune would have deleted it.
    released = {(r.get('email') or '').strip().lower()
                for r in load(os.path.join(ROOT, 'data', 'catch_all_released.csv'))}

    rows = load(MASTER)
    before = sum(1 for r in rows if sendable(r))

    freed, heldca, dropped, notop = [], [], [], []
    for r in rows:
        e = (r.get('email') or '').strip().lower()
        v = verdict.get(e)
        if not v:
            continue
        parts = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
                 if x.strip()]
        if HOLD not in parts:
            continue
        r['verified_status'] = v
        rest = [p for p in parts if p not in (HOLD, 'not verified')]
        if v == 'ok' and e in NOT_AN_OPERATOR:
            r['blocked_reason'] = '; '.join(
                rest + ['not an operator (%s)' % NOT_AN_OPERATOR[e]])
            notop.append(r)
        elif v == 'ok' or (v == 'catch_all' and e in released):
            r['blocked_reason'] = '; '.join(rest)
            freed.append(r)
        elif v == 'catch_all':
            # same bucket the first-round catch-alls sit in, so the one
            # reputation decision covers all of them together
            r['blocked_reason'] = '; '.join(rest + [CATCHALL])
            heldca.append(r)
        else:
            r['blocked_reason'] = '; '.join(
                rest + ['failed verification (%s)' % v])
            dropped.append(r)
        if 'mailable' in r:
            r['mailable'] = 'yes' if v == 'ok' and not rest else 'no'

    print()
    print('%3d released, now send-ready' % len(freed))
    print('%3d catch-all, held with the other 323' % len(heldca))
    print('%3d invalid or unknown, dropped' % len(dropped))
    print('%3d verified good but a franchisor inbox, held' % len(notop))
    for r in notop:
        print('      %-30s %s'
              % (r.get('email'), NOT_AN_OPERATOR[(r.get('email') or '').lower()]))
    print()
    for r in sorted(freed, key=lambda r: r.get('restaurant') or ''):
        print('   %-34s %-26s %-13s %s'
              % ((r.get('email') or '')[:34], (r.get('restaurant') or '')[:26],
                 (r.get('source') or '')[:13], (r.get('sequence') or '')[:12]))

    if not args.go:
        print()
        print('report only. Re-run with --go to write it.')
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
