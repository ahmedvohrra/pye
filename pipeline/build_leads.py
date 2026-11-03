"""Turn fdd_extract.py output into a mailable lead list.

Keeps only the Item 20 tables that actually carry a contact, and pulls the
franchisee name out by column position (walking back from the contact column)
rather than by name dictionary -- a dictionary loses the South Asian names that
dominate this segment.

  python build_leads.py dunkin_item20.csv -o dunkin_leads.csv
"""
import argparse
import collections
import csv
import re

EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
SUFFIX = set(
    'st street streets rd road roads ave avenue avenues blvd boulevard dr drive '
    'drives pkwy parkway parkways ln lane lanes hwy highway way ways ct court '
    'courts ter terrace pl place places cir circle sq square trl trail trails '
    'plaza mall center centre ste suite unit apt bldg building fl floor n s e w '
    'ne nw se sw rt rte route tbd loop pike run crossing commons landing'.split())
ENT = re.compile(r'\b(LLC|L\.L\.C|INC|CORP|LTD|LP|CO|COMPANY|ENTERPRISES|HOLDINGS'
                 r'|GROUP|TRUST|ASSOC|PARTNERS|MANAGEMENT)\b', re.I)

# Item 20 tables worth mailing, best first. "operating" is deliberately excluded:
# it is the biggest table and the least contactable.
KEEP = ['signed_not_open', 'developers', 'transfers', 'ceased']

import json as _json
import os as _os
PLACE = set(_json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                                          'place_tokens.json'))))


def name_before(seg):
    """The franchisee column sits between the address and the contact column.
    Walk back over trailing Title-Case words; stop at a digit or street word."""
    out = []
    for tok in reversed(seg.split()):
        c = tok.strip(',.')
        if not c:
            break
        if any(ch.isdigit() for ch in c):
            break
        if c.lower() in SUFFIX:
            break
        if not re.fullmatch(r"[A-Za-z][A-Za-z'\-.]*", c):
            break
        out.append(c)
        if len(out) >= 3:
            break
    out.reverse()
    while out and out[0].lower() in SUFFIX:
        out.pop(0)
    # a 3-token result whose first token is a place word is address spill
    # ("Mount Vernon St Jennifer Deluca" -> "Jennifer Deluca")
    if len(out) == 3 and out[0].lower() in PLACE:
        out = out[1:]
    n = ' '.join(out)
    if not (1 <= n.count(' ') <= 2) or len(n) < 5 or ENT.search(n):
        return ''
    return n


STATE_NAMES = set('''alabama alaska arizona arkansas california colorado connecticut delaware
florida georgia hawaii idaho illinois indiana iowa kansas kentucky louisiana maine maryland
massachusetts michigan minnesota mississippi missouri montana nebraska nevada hampshire jersey
mexico york carolina dakota ohio oklahoma oregon pennsylvania rhode island tennessee texas utah
vermont virginia washington west wisconsin wyoming columbia puerto rico
north south new rhode district of'''.split())
AGENCY = re.compile(r'(\.gov\b|service of process|attorney general|department of|commissioner'
                    r'|securities|consumer protection|secretary of state|bond\.?claims'
                    r'|surety|thehartford|registered agent)', re.I)


def is_agency(name, email, line):
    if email and '.gov' in email:
        return True
    if AGENCY.search(line):
        return True
    toks = [t.lower() for t in name.split()]
    if not toks:
        return False
    if all(t in STATE_NAMES for t in toks):        # "NEW YORK", "NORTH DAKOTA"
        return True
    # A place-shaped name with no email is address spill ("North Tower"). With a
    # real franchisee email it is far more likely a surname that doubles as a
    # place, so keep it.
    return not email and all(t in PLACE for t in toks)


def split_name(n):
    b = n.split()
    return (b[0], b[-1]) if len(b) >= 2 else ('', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='leads.csv')
    ap.add_argument('--brand', default='')
    ap.add_argument('--kinds', default=','.join(KEEP))
    a = ap.parse_args()

    keep = set(a.kinds.split(','))
    rows = list(csv.DictReader(open(a.infile, encoding='utf-8')))
    out, seen = [], set()
    for r in rows:
        if r['kind'] not in keep:
            continue
        line = r['line']
        m = EMAIL.search(line)
        email = m.group(0).lower() if m else ''
        seg = line[:m.start()] if m else line
        nm = name_before(seg)
        if not (email or nm):
            continue
        if is_agency(nm, email, line):     # state regulators are not prospects
            continue
        first, last = split_name(nm)
        key = (email, nm.lower())
        if key in seen:
            continue
        seen.add(key)
        # fdd_extract_batch.py writes one file for every brand at once, so the
        # brand is a column. A single-brand file from fdd_extract.py has none,
        # and --brand names it.
        out.append({'brand': r.get('brand') or a.brand,
                    'kind': r['kind'], 'state': r['state'],
                    'first_name': first, 'last_name': last, 'contact_name': nm,
                    'email': email, 'phone': r['phone'],
                    'source_line': line[:200]})

    # Sequence-D merge fields: how many new stores is this person opening, where.
    # Group by person, not by mailbox -- partners share a mailbox.
    def pkey(r):
        return r['contact_name'].lower() or r['email']

    opening = collections.Counter()
    cities = collections.defaultdict(list)
    for r in out:
        if r['kind'] != 'signed_not_open':
            continue
        k = pkey(r)
        opening[k] += 1
        m = re.match(r"^([A-Z]{2})\s+([A-Za-z .'-]+?)\s+\d{6}", r['source_line'])
        if m:
            cities[k].append('{}, {}'.format(m.group(2).strip(), m.group(1)))

    SEQ = {'signed_not_open': 'D - opening a location',
           'developers': 'D - opening a location',
           'transfers': 'D - opening a location',
           'ceased': 'skip / research'}
    for r in out:
        k = pkey(r)
        r['new_stores_opening'] = opening.get(k, '') if r['kind'] == 'signed_not_open' else ''
        r['opening_cities'] = '; '.join(dict.fromkeys(cities.get(k, [])))[:120]
        r['sequence'] = SEQ[r['kind']]

    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['brand', 'kind', 'sequence', 'state',
                                          'first_name', 'last_name', 'contact_name',
                                          'email', 'phone', 'new_stores_opening',
                                          'opening_cities', 'source_line'])
        w.writeheader()
        w.writerows(out)

    by = collections.Counter(r['kind'] for r in out)
    both = sum(1 for r in out if r['email'] and r['contact_name'])
    print('{} contactable rows -> {}'.format(len(out), a.out))
    for k, v in by.most_common():
        print('   {:16s} {}'.format(k, v))
    print('   with email          {}'.format(sum(1 for r in out if r['email'])))
    print('   with name           {}'.format(sum(1 for r in out if r['contact_name'])))
    print('   with BOTH           {}'.format(both))


if __name__ == '__main__':
    main()
