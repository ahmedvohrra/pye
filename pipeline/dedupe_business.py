"""One business, one contact.

131 of our send-ready rows sit on 51 shared domains: American Social has six
contacts, Sugarfire six, Flour Bakery five. Mailing six people at one company in
the same week is not six times the reach, it is a spam pattern. Inbox providers
cluster on recipient domain, so the second and third copy make the first one
land worse.

It also reads badly on the human side. Two managers comparing notes on an
identical email from a stranger is a worse outcome than one of them reading it.

Which contact survives, in order:

  1. a named person over a role inbox        -- someone to reply, not a queue
  2. a seniority hint in the title           -- owner/founder/president/GM
  3. a personal local-part over a generic    -- adam@ over hello@
  4. anything else, deterministically        -- alphabetical, so reruns match

The losers are not deleted. They are kept with mailable=no and a reason, so if
the winner bounces there is a documented second choice rather than a guess.

  python dedupe_business.py ../master_with_copy.csv -o ../master_with_copy.csv
"""
import argparse
import collections
import csv
import re

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mail_domains import is_consumer      # one shared list, see that module

SENIOR = re.compile(
    r'\b(owner|founder|co-?founder|president|principal|partner|ceo|coo|cfo|'
    r'proprietor|managing (member|director|partner)|general manager|gm|'
    r'director of operations|vp|vice president)\b', re.I)

GENERIC_LOCAL = {'info', 'contact', 'hello', 'catering', 'events', 'office',
                 'admin', 'orders', 'reservations', 'management', 'sales',
                 'general', 'mail', 'team', 'book', 'bookings', 'press',
                 'media', 'support', 'help', 'eat', 'order'}


def rank(r):
    """Lower sorts first, so the best contact wins."""
    local = r['email'].split('@')[0].lower()
    named = 1 if (r.get('first_name') or '').strip() else 2
    senior = 1 if SENIOR.search(r.get('title') or '') else 2
    generic = 2 if local in GENERIC_LOCAL else 1
    # Someone at the business named this person for us, so they win. The
    # referrer keeps its sequence and used to win the pick, which held the
    # referral back as "one contact per business" (Maggie McFly's, Half
    # Shell, 2026-11-10).
    referral = 0 if r.get('source') == 'referral' else 1
    return (referral, named, senior, generic, r['email'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='master_deduped.csv')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    for r in rows:
        r.setdefault('business_dupe', '')

    # group only rows that would actually be mailed, on a real business domain
    groups = collections.defaultdict(list)
    for r in rows:
        if not r.get('sequence'):
            continue
        d = (r.get('domain') or '').lower()
        if not d or is_consumer(d):
            continue          # a shared consumer domain is not a shared business
        groups[d].append(r)

    demoted = 0
    affected = 0
    for d, g in groups.items():
        if len(g) < 2:
            continue
        affected += 1
        g.sort(key=rank)
        winner = g[0]
        winner['business_dupe'] = 'primary contact for {}'.format(d)
        for loser in g[1:]:
            loser['business_dupe'] = 'held back, {} already contacted at {}'.format(
                winner['email'], d)
            loser['mailable'] = 'no'
            reason = loser.get('blocked_reason', '')
            loser['blocked_reason'] = '; '.join(
                x for x in [reason, 'one contact per business'] if x)
            demoted += 1

    fields = list(rows[0].keys())
    if 'business_dupe' not in fields:
        fields.append('business_dupe')
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    still = sum(1 for r in rows if r.get('sequence') and r.get('mailable') != 'no'
                or (r.get('sequence') and 'one contact per business'
                    not in (r.get('blocked_reason') or '')))
    print('{} businesses had more than one contact'.format(affected))
    print('{} rows held back so one person per business gets the email'.format(demoted))
    print('{} send-ready rows remain'.format(
        sum(1 for r in rows if r.get('sequence')
            and 'one contact per business' not in (r.get('blocked_reason') or ''))))
    print('\nheld-back rows are kept, not deleted -- see business_dupe for who won')
    print('-> {}'.format(a.out))


if __name__ == '__main__':
    main()
