"""Multi-unit franchisees from the Item 20 *operating* tables.

fdd_all_leads.csv keeps three of Item 20's tables: signed_not_open,
developers and transfers. The `operating` table was left out, and for most
brands that is right, because the operating list is mostly outlet addresses
with no contact on them.

But across the 70 brands already extracted, 112 distinct food-brand operating
rows do carry a real email and were never used. They are people running
Dunkin' and 7 Brew stores today, which for a counter kiosk is a better
prospect than someone whose store has not opened.

The unit count comes free. Item 20 lists one line per outlet, so an email
appearing against six addresses is a six-store operator. That is a measured
count from the franchisor's own filing, not a guess, and it is written into
units_evidence so it can be checked.

Only operators at 3+ outlets are written out, because those pass Jegil's rule
on size alone and need no POS. The 1- and 2-store ones are left for if the
rule is ever relaxed.

They get sequence H, which never names a POS, because Item 20 does not say
what POS anyone runs.

Grouping by email was the first cut and it does not survive contact with the
data. 7 Brew prints one `*7binquiry@gmail.com` territory mailbox per operator
and Dunkin' prints almost no email at all, so an email-grouped run returns 38
franchise-inquiry inboxes, one address belonging to the franchisor's own staff,
and no business name to put in the copy. Those are not leads.

`--entities` groups by the operator entity printed at the end of each outlet
line instead. That reaches the operators who have no email in the filing, which
is almost all of them, and the output is an enrichment TARGET list, not a send
list: entity, exact unit count, states and cities, for resolving the owner
through city business-licence data. Nothing here is mailable until that step
has found a human and an address.

  python fdd_operating.py             report, grouped by email
  python fdd_operating.py --write     write the email-grouped file
  python fdd_operating.py --entities  report, grouped by operator entity
  python fdd_operating.py --entities --write --max-units 20
"""
import argparse
import collections
import csv
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'data', 'fdd', 'fdd_item20_all.csv')
USED = os.path.join(ROOT, 'data', 'fdd', 'fdd_all_leads.csv')
OUT = os.path.join(ROOT, 'data', 'fdd', 'fdd_operating_multiunit.csv')
ENT_OUT = os.path.join(ROOT, 'data', 'fdd', 'fdd_operating_entities.csv')
MIN_UNITS = 3

# The screen graded by filing quality, not by industry, so the A/B set holds
# estate agents, swim schools and a biohazard cleaner alongside the food.
NOT_FOOD = re.compile(
    r'keller williams|realty|swim school|metal supermarket|redline|biosweep|'
    r'designery|cookie cutters|athletic|fitness|gym|salon|spa|auto|tutor|'
    r'learning|massage|dental|insur|home ?care|senior|pet|lawn|roof|storage|'
    r'travel|wyndham|wingate|hotel|clean', re.I)


# The entity name trails the last phone number on an outlet line. Some lines
# lost the front of the name in the PDF column split and arrive as a bare
# suffix ("LLC", "INCORPORATED", "TEXAS LLC"): 911 of 11,507 rows. Those are
# not recoverable from this CSV, so they are grouped by phone instead and
# marked, rather than silently becoming an operator called "LLC" with 137
# stores.
PHONE = re.compile(r'\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}')
SUFFIX_ONLY = re.compile(
    r'^(llc|l\.l\.c\.?|inc\.?|incorporated|corp\.?|corporation|ltd\.?|lp|'
    r'l\.p\.?|co\.?|company|group|holdings|partners|enterprises|'
    r'[a-z]{2} llc|texas llc|n/?a)$', re.I)

# Entities that appear in Item 20 as the named franchisee but are not an
# operator we can sell a counter kiosk to. Commissaries are a Dunkin' supply
# entity, not a store. Travel plazas, fuel stops and contract caterers host a
# branded counter inside someone else's building, so the kiosk decision is not
# theirs and the unit count is not a restaurant count.
NOT_PROSPECT = re.compile(
    r'commissary|travel (plaza|center|centre)|truck ?stop|pilot travel|'
    r'applegreen|compass group|aramark|sodexo|delaware north|hmshost|'
    r'university|college|hospital|medical cent|airport|casino|'
    r'hospitality (management|group) llc', re.I)


def entity(line):
    """The operator entity printed after the last phone number, or ''."""
    m = None
    for m in PHONE.finditer(line or ''):
        pass
    if not m:
        return ''
    name = re.sub(r'\s+', ' ', line[m.end():]).strip(' ,.-')
    # 7 Brew prints a territory inquiry mailbox where Dunkin' prints the
    # entity, so without this the email itself becomes the operator name.
    if '@' in name:
        return ''
    return '' if len(name) < 5 or SUFFIX_ONLY.match(name) else name


def norm(name):
    """Fold punctuation and legal-suffix spelling so one operator is one key."""
    n = name.upper()
    n = re.sub(r'\bL\.L\.C\.?\b', 'LLC', n)
    n = re.sub(r'\bL\.P\.?\b', 'LP', n)
    n = re.sub(r'\bINCORPORATED\b', 'INC', n)
    n = re.sub(r'\bCORPORATION\b', 'CORP', n)
    n = re.sub(r'[^A-Z0-9 ]', ' ', n)
    return re.sub(r'\s+', ' ', n).strip()



# A name that is one generic word plus a legal suffix ("DONUTS, INC") has
# almost certainly lost its front in the PDF column split, the same way the
# bare-suffix rows did. There is no way to recover it here and dropping it
# would lose a real operator, so it is kept and flagged for the person doing
# the licence lookup.
GENERIC_HEAD = re.compile(
    r'^(DONUTS?|COFFEE|FOODS?|PIZZA|RESTAURANTS?|BRANDS?|VENTURES?|'
    r'ENTERPRISES?|HOLDINGS?|MANAGEMENT|OPERATIONS?|STORES?|GROUP) '
    r'(LLC|INC|CORP|LTD|LP)$')


def name_quality(name):
    """'ok', or a warning that the name looks front-truncated."""
    words = norm(name).split()
    if len(words) <= 2 and GENERIC_HEAD.match(' '.join(words)):
        return 'possibly truncated'
    return 'ok'


def phone_of(line):
    m = None
    for m in PHONE.finditer(line or ''):
        pass
    return re.sub(r'\D', '', m.group(0)) if m else ''


def load(p):
    with io.open(p, encoding='utf-8-sig') as fh:
        return list(csv.DictReader(fh))


def entities(rows, min_units, max_units, write):
    """Group the operating table by operator entity instead of by email."""
    live = [r for r in rows
            if r.get('kind') == 'operating'
            and not NOT_FOOD.search(r.get('brand') or '')]

    by = collections.defaultdict(list)
    lost = collections.defaultdict(list)
    for r in live:
        name = entity(r.get('line') or '')
        if name:
            by[norm(name)].append((name, r))
        else:
            ph = phone_of(r.get('line') or '')
            if ph:
                lost[ph].append(r)

    print('food operating rows        : %d' % len(live))
    print('named entities             : %d' % len(by))
    print('rows with the name lost    : %d in %d phone groups'
          % (sum(len(v) for v in lost.values()), len(lost)))

    dropped = {k: v for k, v in by.items() if NOT_PROSPECT.search(k)}
    for k in dropped:
        del by[k]
    print('dropped as not a prospect  : %d entities, %d outlets'
          % (len(dropped), sum(len(v) for v in dropped.values())))
    if dropped:
        print('                             %s'
              % ', '.join('%s (%d)' % (k[:26], len(v))
                          for k, v in sorted(dropped.items(),
                                             key=lambda x: -len(x[1]))[:6]))

    keep = {k: v for k, v in by.items()
            if min_units <= len(v) <= max_units}
    print('operators at %d-%d outlets  : %d, covering %d outlets'
          % (min_units, max_units, len(keep), sum(len(v) for v in keep.values())))

    out = []
    for k, v in sorted(keep.items(), key=lambda kv: -len(kv[1])):
        rs = [r for _, r in v]
        states = sorted({(r.get('state') or '').strip() for r in rs if r.get('state')})
        cities = sorted({c for c in (city_of(r.get('line') or '') for r in rs) if c})
        out.append({
            'operator': v[0][0],
            'brand': rs[0].get('brand') or '',
            'units': len(v),
            'states': ' '.join(states),
            'cities': '; '.join(cities[:8]),
            'phones': ' '.join(sorted({phone_of(r.get('line') or '')
                                       for r in rs})[:3]),
            'units_evidence': 'Item 20 operating list, %d outlets' % len(v),
            'name_quality': name_quality(v[0][0]),
            'needs': 'owner name via city business licence, then email',
        })

    print()
    print('%-40s %5s %-8s %s' % ('operator', 'units', 'states', 'brand'))
    for r in out[:20]:
        print('%-40s %5d %-8s %s'
              % (r['operator'][:40], r['units'], r['states'][:8], r['brand'][:18]))
    if len(out) > 20:
        print('... and %d more' % (len(out) - 20))

    if not write:
        print()
        print('nothing written. pass --write.')
        return
    cols = ['operator', 'brand', 'units', 'states', 'cities', 'phones',
            'units_evidence', 'name_quality', 'needs']
    with io.open(ENT_OUT, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    print()
    print('wrote %d operators -> %s' % (len(out), ENT_OUT))
    print('This is an enrichment TARGET list, not a send list. No emails yet.')


def city_of(line):
    """The city, which Item 20 prints after the two-letter state."""
    m = re.match(r'\s*([A-Z]{2})\s+(.+?)\s+\d{4,6}\b', line or '')
    return m.group(2).strip() if m else ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--entities', action='store_true',
                    help='group by operator entity, not by email')
    ap.add_argument('--min-units', type=int, default=MIN_UNITS)
    ap.add_argument('--max-units', type=int, default=10 ** 6)
    a = ap.parse_args()

    if a.entities:
        return entities(load(SRC), a.min_units, a.max_units, a.write)

    used = {(r.get('email') or '').strip().lower() for r in load(USED)}
    rows = load(SRC)
    live = [r for r in rows
            if r.get('kind') == 'operating'
            and '@' in (r.get('email') or '')
            and (r.get('email') or '').strip().lower() not in used
            and not NOT_FOOD.search(r.get('brand') or '')]

    by = collections.defaultdict(list)
    for r in live:
        by[(r.get('email') or '').strip().lower()].append(r)

    print('unused food operating rows : %d' % len(live))
    print('distinct operators         : %d' % len(by))
    spread = collections.Counter(len(v) for v in by.values())
    print('outlets per operator       : %s'
          % ', '.join('%d->%d' % (k, spread[k]) for k in sorted(spread)))

    keep = {e: v for e, v in by.items() if len(v) >= MIN_UNITS}
    print('operators at %d+ outlets    : %d  <- written out'
          % (MIN_UNITS, len(keep)))
    print('operators at 1-2 outlets   : %d  (held, would need the ICP rule'
          ' relaxed)' % (len(by) - len(keep)))

    out = []
    for e, v in sorted(keep.items(), key=lambda kv: -len(kv[1])):
        states = sorted({(r.get('state') or '').strip() for r in v if r.get('state')})
        out.append({
            'email': e,
            'brand': v[0].get('brand') or '',
            'kind': 'operating',
            'sequence': 'H - they run several locations',
            'state': states[0] if states else '',
            'phone': (v[0].get('phone') or ''),
            'units': len(v),
            'units_evidence': 'Item 20 operating list, %d outlets: %s'
                              % (len(v),
                                 '; '.join((r.get('line') or '')[:60]
                                           for r in v[:3])),
        })

    print()
    print('%-34s %-5s %s' % ('operator', 'units', 'brand'))
    for r in out[:15]:
        print('%-34s %5d %s' % (r['email'][:34], r['units'], r['brand'][:26]))
    if len(out) > 15:
        print('... and %d more' % (len(out) - 15))

    if not a.write:
        print('\nnothing written. pass --write.')
        return
    cols = ['email', 'brand', 'kind', 'sequence', 'state', 'phone', 'units',
            'units_evidence']
    with io.open(OUT, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    print('\nwrote %d operators -> %s' % (len(out), OUT))


if __name__ == '__main__':
    main()
