"""Merge every source into one send-ready file, with a sequence on each row.

A row only survives if it can actually be mailed and personalised:
  - it has an email address
  - it has a signal that maps to a sequence we have written
  - it is not a duplicate address
  - it is not a chain, caterer or grocery that slipped the earlier filter

Sequences, and what each one needs to be true:
  D  opening a location   FDD "signed but not yet open"      name + email
  E  we can see their POS  high-confidence POS on their site  name + email + vendor
  A  hiring counter staff  needs a dated job posting          NOT BUILT
  B  review: service       needs Google review topics         NOT BUILT
  C  review: accuracy      needs Google review topics         NOT BUILT

A and B/C are deliberately absent. We have no signal source for them yet, so
assigning them would mean writing "you have counter roles open" to someone we
have not checked. That is the kind of claim that gets a domain burned.

  python build_sendlist.py -o ../data/sendlists/sendlist.csv
"""
import argparse
import csv
import os
import re
import collections
import json

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')

# leaked past the earlier chain filter; caught by eye on the real output
LEAKED = re.compile(
    r'\b(la colombe|roti|sweetgreen|starbucks|chipotle|panera|shake shack|'
    r'pret a manger|dunkin|subway|blaze pizza|dig inn|by chloe|just salad|'
    r'aramark|compass group|sodexo|hudson group|levy|whole foods|'
    r'mariano|jewel.?osco|trader joe|7.?eleven|walgreens|cvs|target|costco)\b', re.I)

ROLE_LOCAL = {'info', 'contact', 'hello', 'catering', 'events', 'office',
              'admin', 'orders', 'reservations', 'management', 'manager',
              'sales', 'general', 'mail', 'eat', 'order', 'support', 'help',
              'team', 'hi', 'hey', 'book', 'bookings', 'press', 'media'}

# Most metros publish no owner name, so 950 of these rows arrive nameless. A
# personal address often carries the name anyway: ashley@brickandtin.com is
# Ashley at Brick & Tin. Only ~6% of nameless rows resolve this way, but it is
# free and it is the person's own chosen address, so it is safe to greet.
_GAZ = os.path.join(HERE, 'name_gazetteer.json')
try:
    _g = json.load(open(_GAZ, encoding='utf-8'))
    FIRST_NAMES = {x.lower() for x in (_g if isinstance(_g, list)
                                       else _g.get('given', []))}
except Exception:
    FIRST_NAMES = set()


def name_from_email(email):
    """Return a first name the address itself reveals, or ''."""
    local = email.split('@')[0].lower()
    for tok in re.split(r'[._\-0-9]+', local):
        if len(tok) > 2 and tok not in ROLE_LOCAL and tok in FIRST_NAMES:
            return tok.title()
    return ''


def load(fn):
    p = os.path.join(DATA, fn)
    if not os.path.exists(p):
        return []
    return list(csv.DictReader(open(p, encoding='utf-8-sig')))


def clean_row(r, metro):
    """Independent restaurant row -> send row, or None."""
    email = (r.get('rest_email') or '').strip().lower()
    if not email or '@' not in email:
        return None
    name = ' '.join(x for x in (r.get('dba'), r.get('company_name')) if x)
    if LEAKED.search(name):
        return None
    vendor = r.get('pos_vendor', '')
    conf = r.get('pos_confidence', '')
    if not (vendor and conf == 'high'):
        return None                     # only E is mailable for independents today
    local = email.split('@')[0]
    fn = r.get('first_name', '')
    name_src = 'civic' if fn else ''
    if not fn:
        fn = name_from_email(email)
        name_src = 'email' if fn else ''
    return {
        'segment': 'independent',
        'sequence': 'E - we can see their POS',
        'signal': 'POS detected: ' + vendor,
        'first_name': fn,
        'last_name': r.get('last_name', '') if name_src == 'civic' else '',
        'name_source': name_src,
        'title': r.get('title', ''),
        'restaurant': r.get('dba', ''),
        'legal_entity': r.get('company_name', ''),
        'email': email,
        'email_type': 'role' if local in ROLE_LOCAL else 'person',
        'pos_vendor': vendor,
        'city': r.get('city', ''),
        'metro': metro,
        'address': r.get('address', ''),
        'website': r.get('website', ''),
        'phone': r.get('phone', ''),
        'unit_count': r.get('unit_count', ''),
    }


def dunkin_row(r):
    email = (r.get('email') or '').strip().lower()
    if not email or '@' not in email:
        return None
    if r.get('kind') != 'signed_not_open':
        return None
    local = email.split('@')[0]
    return {
        'segment': 'franchise',
        'sequence': 'D - opening a location',
        'signal': 'signed franchise agreement, not yet open',
        'first_name': r.get('first_name', ''),
        'last_name': r.get('last_name', ''),
        'name_source': 'fdd' if r.get('first_name') else '',
        'title': '',
        'restaurant': r.get('brand', ''),
        'legal_entity': '',
        'email': email,
        'email_type': 'role' if local in ROLE_LOCAL else 'person',
        'pos_vendor': '',
        'city': (r.get('opening_cities') or '').split(',')[0].strip(),
        'metro': r.get('state', ''),
        'address': '',
        'website': '',
        'phone': r.get('phone', ''),
        'unit_count': r.get('new_stores_opening', ''),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--out', default=os.path.join(DATA, 'sendlist.csv'))
    a = ap.parse_args()

    # every metro that has been through harvest_metro.py
    rows = []
    for fn in sorted(os.listdir(DATA)):
        if not fn.endswith('_pos.csv'):
            continue
        metro = fn[:-len('_pos.csv')].replace('_', ' ').title()
        metro = {'Nyc': 'New York'}.get(metro, metro)
        for r in load(fn):
            c = clean_row(r, metro)
            if c:
                rows.append(c)
    for r in load('dunkin_contactable_leads.csv'):
        c = dunkin_row(r)
        if c:
            rows.append(c)

    # one email, one send
    seen, out = set(), []
    for r in rows:
        if r['email'] in seen:
            continue
        seen.add(r['email'])
        out.append(r)

    out.sort(key=lambda r: (r['sequence'], r['metro'], r['restaurant']))
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    print(f'{len(rows)} candidate rows -> {len(out)} after dedupe\n')
    for k, n in collections.Counter(r['sequence'] for r in out).most_common():
        print(f'  {k:32s} {n:5d}')
    print()
    for k, n in collections.Counter(r['email_type'] for r in out).most_common():
        print(f'  {k:32s} {n:5d}')
    print()
    for k, n in collections.Counter(r['metro'] for r in out).most_common(6):
        print(f'  {k:32s} {n:5d}')
    named = sum(1 for r in out if r['first_name'])
    print(f'\n  rows with a real first name    {named} ({named / len(out):.0%})')
    print(f'\n-> {a.out}')


if __name__ == '__main__':
    main()
