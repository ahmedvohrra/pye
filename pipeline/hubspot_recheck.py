"""Re-check the send list against Jegil's CRM without pulling it again.

hubspot_suppress.py pulled 102,461 contacts on 2026-10-09 and wrote
data/hubspot_overlap.csv, which build_master.py reads to block anyone already
in the client's CRM. Every source added since then (apollo_skytab,
pos_directory and a later website scrape) was never checked against it,
because the overlap file is a snapshot and nothing regenerates it. On
2026-10-28 that left 106 send-ready addresses that are already HubSpot
contacts, 47 of them from the Apollo SkyTab list, which turned out to be
Jegil's own saved list.

The CRM pull takes several minutes and costs an API round trip per page. The
join does not. This redoes the join against the files already on disk and
rewrites the overlap file, so the check is cheap enough to run after every
import instead of once.

Same person blocks. Same company only annotates, which is build_master's
rule and not changed here: a colleague in the CRM from 2022 is not a reason
to skip the owner, and that call is Jegil's.

  python hubspot_recheck.py              # report, rewrite the overlap file
  python hubspot_recheck.py --apply      # also block them in the master
"""
import argparse
import collections
import csv
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

MASTER = os.path.join(ROOT, 'master_with_copy.csv')
CONTACTS = os.path.join(ROOT, 'data', 'hubspot_contacts.csv')
COMPANIES = os.path.join(ROOT, 'data', 'hubspot_companies_raw.csv')
OVERLAP = os.path.join(ROOT, 'data', 'hubspot_overlap.csv')
BLOCK = 'already in HubSpot'

# A shared mail provider is not a company, so a match on it says nothing.
FREEMAIL = {'gmail.com', 'yahoo.com', 'hotmail.com', 'aol.com', 'outlook.com',
            'icloud.com', 'me.com', 'comcast.net', 'msn.com', 'live.com',
            'att.net', 'verizon.net', 'sbcglobal.net', 'bellsouth.net',
            'ymail.com', 'frontier.com', 'cox.net', 'usa.com'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true',
                    help='block the same-person matches in the master')
    a = ap.parse_args()

    people = {}
    for r in csv.DictReader(io.open(CONTACTS, encoding='utf-8-sig')):
        e = (r.get('email') or '').strip().lower()
        if e:
            people[e] = r
    firms = {}
    for r in csv.DictReader(io.open(COMPANIES, encoding='utf-8-sig')):
        d = (r.get('domain') or '').strip().lower().replace('www.', '')
        if d and d not in FREEMAIL:
            firms.setdefault(d, r)
    print('HubSpot: %d contacts, %d company domains' % (len(people), len(firms)))

    rows = list(csv.DictReader(io.open(MASTER, encoding='utf-8-sig')))
    ready = [r for r in rows if sendable(r)]
    print('%d rows, %d of them send-ready' % (len(rows), len(ready)))

    # Every row with an address, not only the send-ready ones. The overlap
    # file is what build_master reads to apply the block, so a pass over the
    # send list alone would drop everyone this script had already blocked and
    # the next rebuild would quietly let all of them back in. That happened
    # within minutes of writing it: a second run found 0 same-person rows
    # because the first run's 106 were no longer send-ready.
    same_person, same_company = [], []
    for r in rows:
        if not (r.get('email') or '').strip():
            continue
        e = r['email'].strip().lower()
        if e in people:
            same_person.append((r, people[e]))
            continue
        d = e.split('@')[-1]
        if d in firms:
            same_company.append((r, firms[d]))

    live = [t for t in same_person if sendable(t[0])]
    print()
    print('already a HubSpot contact (blocks):  %d, %d of them still sending'
          % (len(same_person), len(live)))
    print('company already in HubSpot (note):   %d' % len(same_company))
    print()
    by = collections.Counter(r.get('source') for r, _ in live)
    for k, v in by.most_common():
        print('   %-16s %d' % (k, v))

    with io.open(OVERLAP, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['kind', 'email', 'restaurant', 'sequence', 'hs_name',
                    'hs_company', 'hs_stage', 'hs_created'])
        for r, h in same_person:
            w.writerow(['same person', r['email'], r.get('restaurant'),
                        r.get('sequence'),
                        ' '.join(x for x in (h.get('firstname'),
                                             h.get('lastname')) if x),
                        h.get('company'), h.get('lifecyclestage'),
                        h.get('createdate')])
        for r, h in same_company:
            w.writerow(['same company', r['email'], r.get('restaurant'),
                        r.get('sequence'), '', h.get('name'),
                        h.get('lifecyclestage'), ''])
    print()
    print('rewrote %s' % OVERLAP)

    if not a.apply:
        print('report only. Re-run with --apply to block them in the master.')
        return

    # quiet contacts are let through (hubspot_age.py, the 6-month rule)
    import hubspot_age
    act = hubspot_age.load_activity()
    hit = {r['email'].lower() for r, _ in same_person
           if not hubspot_age.quiet(r['email'], act)}
    n = 0
    for r in rows:
        if r['email'].lower() not in hit:
            continue
        cur = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
               if x.strip()]
        if BLOCK not in cur:
            cur.append(BLOCK)
            n += 1
        r['blocked_reason'] = '; '.join(cur)
        r['mailable'] = 'yes' if not cur else 'no'
    with io.open(MASTER, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print('blocked %d rows; send-ready is now %d'
          % (n, sum(1 for r in rows if sendable(r))))


if __name__ == '__main__':
    main()
