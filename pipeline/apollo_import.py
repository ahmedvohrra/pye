"""Pick a small batch of our strongest rows for Apollo to put a name against.

Apollo searched the other way round was 83% wrong: its Restaurants industry is
built from LinkedIn, so it returns staffing agencies, tourism boards and POS
vendors, because an operator with eight taquerias has no corporate LinkedIn
page and a restaurant-tech startup does.

Flipped, it plays to what Apollo is actually good at. We already know these
businesses are in ICP, we have read their POS off their own ordering link and
counted their stores. What we hold for a lot of them is info@, and nobody
replies as info@. So we hand Apollo the domain and ask only for the human.

Ordered by how much a name is worth on that row: generic inbox first, then the
strength of the signal behind it. Small on purpose, both because the free plan
caps the upload and because 75 credits is 75 names.

  python apollo_import.py              50 rows
  python apollo_import.py -n 25
"""
import argparse
import csv
import os
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

# a person's name on these is worth a credit; on a named inbox it is not
GENERIC = ('info', 'hello', 'contact', 'orders', 'order', 'admin', 'office',
           'mail', 'email', 'inquiries', 'enquiries', 'general', 'manager',
           'management', 'catering', 'events', 'team', 'eat', 'hi')

COLS = ['company', 'website', 'domain', 'city', 'state',
        'what we know', 'email we hold now']


def web_domain(r):
    """The domain Apollo will recognise: the one their SITE is on.

    master's `domain` column is cut from the email address, which is not always
    the same thing. Killer Burger's site is killerburger.com and the inbox we
    hold is hello@killerburgerhouston.com; handing Apollo the second one spends
    a credit looking up a company that is not them. 11 of the first 50 rows
    disagreed this way.
    """
    u = r.get('website') or ''
    try:
        h = urlparse(u if '://' in u else 'http://' + u).netloc.lower()
    except ValueError:
        h = ''
    h = h.split(':')[0]
    if h.startswith('www.'):
        h = h[4:]
    return h or (r.get('domain') or '').lower()


def rank(r):
    """Lower sorts first. Generic inbox first, then signal strength."""
    local = (r.get('email') or '').split('@')[0].lower().strip('0123456789.-_')
    generic = 0 if local in GENERIC else 1

    # a counted store list or a vendor read off their own site is a claim we
    # can put in the email; a row with neither is a weaker place to spend
    try:
        units = int(r.get('units_seen') or 0)
    except ValueError:
        units = 0
    strength = 0 if (units >= 3 and r.get('pos_vendor')) else \
               1 if units >= 3 else \
               2 if r.get('pos_evidence') else 3
    return (generic, strength, -units)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-n', type=int, default=50)
    ap.add_argument('-o', '--out',
                    default=os.path.join(ROOT, 'build', 'apollo-import.csv'))
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r) and r.get('domain') and r.get('website')]

    # one row per domain, or we spend two credits asking about one business
    seen, uniq = set(), []
    for r in sorted(rows, key=rank):
        d = web_domain(r)
        if d and d not in seen:
            seen.add(d)
            uniq.append(r)
    picked = uniq[:a.n]

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in picked:
            try:
                units = int(r.get('units_seen') or 0)
            except ValueError:
                units = 0
            know = []
            if units >= 3:
                know.append('%d locations' % units)
            if r.get('pos_vendor'):
                know.append('on %s' % r['pos_vendor'])
            w.writerow({
                'company': r['restaurant'],
                'website': r['website'],
                'domain': web_domain(r),
                'city': r['city'],
                'state': r['state'],
                'what we know': ', '.join(know),
                'email we hold now': r['email'],
            })

    gen = sum(1 for r in picked
              if (r.get('email') or '').split('@')[0].lower().strip('0123456789.-_') in GENERIC)
    print('%d rows -> %s' % (len(picked), a.out))
    print('  %d of them are a generic inbox today' % gen)
    print('  %d send-ready rows had a domain to choose from' % len(uniq))


if __name__ == '__main__':
    main()
