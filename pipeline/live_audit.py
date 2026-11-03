"""Compare what is LOADED in Instantly against what the pipeline says is sendable.

launch_check compares the build to the export. This compares the export to
REALITY, which is a different question and the one that matters once campaigns
are live: an upload is a snapshot, and every suppression rule added after it
leaves rows in the campaign that the pipeline now refuses to mail.

Found on 2026-10-14, the morning after launch: admissions@eiu.edu, Eastern
Illinois University's admissions office, sitting in a live campaign under the
company name of a campus coffee shop. The master had already marked it
"suppressed: not an operator". The campaign was loaded before that rule existed
and nothing re-checked it.

Reports three groups:

  must not be mailed   loaded, but the master now blocks it
  not in the master    loaded, and we hold no row for it at all
  not yet loaded       sendable here, missing from every campaign

Nothing is changed. Pausing or deleting leads is a human decision.

  python live_audit.py
  python live_audit.py -o ../build/live_audit.csv
"""
import argparse
import collections
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import instantly_api as A                                    # noqa: E402
from sendable import sendable                                # noqa: E402


def live_leads():
    """-> {email: [campaign names]} for every lead loaded in Instantly."""
    r = A.api('GET', '/api/v2/campaigns', None, {'limit': 100}) or {}
    out = collections.defaultdict(list)
    for c in (r.get('items') or []):
        name, cid = str(c.get('name')), c['id']
        after, n = None, 0
        while True:
            body = {'campaign': cid, 'limit': 100}
            if after:
                body['starting_after'] = after
            page = A.api('POST', '/api/v2/leads/list', body) or {}
            items = page.get('items') or []
            for lead in items:
                e = (lead.get('email') or '').strip().lower()
                if e:
                    out[e].append(name)
            n += len(items)
            after = page.get('next_starting_after')
            if not after or not items:
                break
        print('   %-34s %4d loaded' % (name[:34], n), flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--out',
                    default=os.path.join(ROOT, 'build', 'live_audit.csv'))
    a = ap.parse_args()

    master = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'),
                                 encoding='utf-8-sig')):
        master[r['email'].strip().lower()] = r

    print('reading every campaign in Instantly', flush=True)
    live = live_leads()
    print('\n%d distinct addresses loaded\n' % len(live))

    blocked, unknown = [], []
    for e, camps in live.items():
        row = master.get(e)
        if row is None:
            unknown.append((e, camps, 'no row in the master'))
        elif not sendable(row):
            blocked.append((e, camps,
                            (row.get('blocked_reason') or 'no reason recorded')))
    sendable_now = {e for e, r in master.items() if sendable(r)}
    missing = sorted(sendable_now - set(live))

    print('MUST NOT BE MAILED, but loaded: %d' % len(blocked))
    for k, n in collections.Counter(b[2][:60] for b in blocked).most_common():
        print('   %-58s %4d' % (k, n))
    print()
    print('loaded but not in the master at all: %d' % len(unknown))
    for e, c, _ in unknown[:10]:
        print('   %-44s %s' % (e[:44], c[0][:24]))
    print()
    print('sendable here but not loaded anywhere: %d' % len(missing))
    for e in missing[:10]:
        print('   %s' % e)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['problem', 'email', 'campaign', 'reason', 'restaurant'])
        for e, camps, why in blocked:
            w.writerow(['must not be mailed', e, '; '.join(camps), why,
                        (master.get(e) or {}).get('restaurant', '')])
        for e, camps, why in unknown:
            w.writerow(['not in master', e, '; '.join(camps), why, ''])
        for e in missing:
            w.writerow(['not loaded', e, '', '',
                        (master.get(e) or {}).get('restaurant', '')])
    print('\n-> %s' % a.out)


if __name__ == '__main__':
    main()
