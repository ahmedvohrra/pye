"""Does Instantly hold exactly the people the send list says, and no others?

This is the check that matters before anything is activated. Everything else
can be fixed afterwards; an email to somebody we decided not to mail cannot.

Four ways it can be wrong, and all four are asked:

  EXTRA       in Instantly, not send-ready now. The dangerous one. A row that
              was uploaded and has since been held, blocked or dropped is
              still sitting in a campaign and will send unless removed.
  MISSING     send-ready, not in Instantly. Harmless to the recipient, but it
              means the campaign is smaller than the plan says.
  MISPLACED   in Instantly, but under a different campaign than the list says.
              Would send the wrong sequence's copy to a real operator.
  DUPLICATE   the same address in more than one campaign. Would mail the same
              person twice, from two different angles.

Reads every lead back from Instantly by paging, rather than trusting counts.

  python reconcile.py            report only
  python reconcile.py --fix      remove the EXTRA leads, with one exception

THE EXCEPTION, AND WHY IT EXISTS
    --fix will not remove a lead Instantly has already contacted, even when
    the send list now says it should not be there. Deleting someone mid
    sequence throws away their reply history and silently cancels their
    remaining follow-ups, and a block added today is usually a decision about
    who to START, not an instruction to abandon a conversation already
    underway.

    The case that forced it: on 2026-10-14 the 409 catch-all rows were held,
    which made yesterday's 24 already-sent catch-alls read as EXTRA. Twenty
    one of those had been mailed and were perfectly fine. Removing them would
    have been a silent, unrecoverable loss, and nothing in the old output
    would have said so. They are now reported under their own heading and
    left alone, for a human to decide.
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
from instantly_api import api, paged                         # noqa: E402
from sendable import sendable                                # noqa: E402

SHORT = {'D': 'D-opening', 'E': 'E-pos', 'G': 'G-own-ordering',
         'C': 'CS-cold-stone',
         'S': 'SO-spoton-skytab',
         'H': 'H-multi-location'}


def call(method, path, body=None, tries=5):
    for i in range(tries):
        try:
            return api(method, path, body)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def wanted(master):
    """email -> campaign name, straight from the send list."""
    out = {}
    with io.open(master, encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            if not sendable(r):
                continue
            key = SHORT.get(r['sequence'][:1])
            if not key:
                print('UNKNOWN sequence %r for %s' % (r['sequence'], r['email']))
                continue
            out[r['email'].lower()] = 'Pye %s %s' % (key, r['copy_variant'])
    return out


def live():
    """email -> [(campaign, lead id, already contacted)] from Instantly."""
    out = collections.defaultdict(list)
    cs = None
    for _ in range(4):
        try:
            cs = paged('/api/v2/campaigns')
            break
        except Exception:
            time.sleep(5)
    if cs is None:
        sys.exit('could not list campaigns')
    for c in cs:
        name = c.get('name') or ''
        start = None
        while True:
            body = {'campaign': c['id'], 'limit': 100}
            if start:
                body['starting_after'] = start
            r = call('POST', '/api/v2/leads/list', body)
            items = r.get('items') or []
            for it in items:
                out[(it.get('email') or '').lower()].append(
                    (name, it.get('id'),
                     bool(it.get('timestamp_last_contact'))))
            start = r.get('next_starting_after')
            if not start or not items:
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-m', '--master',
                    default=os.path.join(ROOT, 'master_with_copy.csv'))
    ap.add_argument('--fix', action='store_true',
                    help='remove EXTRA leads that have not been contacted')
    a = ap.parse_args()

    w, l = wanted(a.master), live()
    print('send list says   : %d leads' % len(w))
    print('Instantly holds  : %d distinct addresses' % len(l))
    print()

    extra = sorted(e for e in l if e not in w)
    missing = sorted(e for e in w if e not in l)
    misplaced = sorted(e for e in w if e in l
                       and w[e] not in [n for n, _, _ in l[e]])
    dupes = sorted(e for e in l if len(l[e]) > 1)

    # an EXTRA that has already been mailed is a different thing entirely
    touched = sorted(e for e in extra if any(c for _, _, c in l[e]))
    fresh = [e for e in extra if e not in set(touched)]

    print('EXTRA     in Instantly, not in the send list : %d' % len(extra))
    print('  of those, never contacted (safe to remove) : %d' % len(fresh))
    print('  of those, ALREADY CONTACTED (left alone)   : %d' % len(touched))
    for e in fresh[:15]:
        print('    %-40s %s' % (e, ', '.join(n for n, _, _ in l[e])))
    if len(fresh) > 15:
        print('    ... and %d more' % (len(fresh) - 15))
    if touched:
        print()
        print('  these were mailed before the list changed. Removing them')
        print('  would cancel their follow-ups and lose their history, so')
        print('  this script will not. Decide deliberately:')
        for e in touched[:15]:
            print('    %-40s %s' % (e, ', '.join(n for n, _, _ in l[e])))
        if len(touched) > 15:
            print('    ... and %d more' % (len(touched) - 15))
    print()
    print('MISSING   in the send list, not in Instantly : %d' % len(missing))
    for e in missing[:10]:
        print('    %-40s should be %s' % (e, w[e]))
    if len(missing) > 10:
        print('    ... and %d more' % (len(missing) - 10))
    print()
    print('MISPLACED under the wrong campaign           : %d' % len(misplaced))
    for e in misplaced[:10]:
        print('    %-40s is in %s, should be %s'
              % (e, ', '.join(n for n, _, _ in l[e]), w[e]))
    print()
    print('DUPLICATE in more than one campaign          : %d' % len(dupes))
    for e in dupes[:10]:
        print('    %-40s %s' % (e, ', '.join(n for n, _, _ in l[e])))
    print()

    if not a.fix:
        print('nothing changed. pass --fix to remove the uncontacted EXTRAs.')
        return

    print('removing %d uncontacted EXTRA lead(s)...' % len(fresh))
    gone = 0
    for e in fresh:
        for name, lid, _ in l[e]:
            try:
                call('DELETE', '/api/v2/leads/%s' % lid)
                gone += 1
            except Exception as ex:
                print('   failed to remove %s: %s' % (e, type(ex).__name__))
    print('removed %d' % gone)
    if touched:
        print('left %d already-contacted lead(s) in place' % len(touched))


if __name__ == '__main__':
    main()
