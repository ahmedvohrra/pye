"""Phone numbers for franchisees whose store has not opened yet.

Item 20 of a franchise filing carries a phone column that we have never used:
20,508 distinct numbers across 59 brands sat in fdd_item20_all.csv and exactly
16 ever reached the master.

Most of them are not worth calling. The `operating` table's number is the
outlet's own line, so it rings a counter during service and an SDR gets a
server. The `ceased` table is people who have left the brand.

The `signed_not_open` and `developers` tables are different in a way that
matters: the store does not exist yet. There is no front desk for the number
to belong to, so it is the operator's own line, and "signed, not yet open" is
the strongest timing signal in the file because they are buying equipment
right now.

Non-food brands are dropped for the same reason as everywhere else: the
screen graded filings by quality, not industry, so estate agents and swim
schools are mixed in.

  python fdd_phones.py                report
  python fdd_phones.py --write        write the list
  python fdd_phones.py --all-tables   include operating outlets too, labelled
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
OUT = os.path.join(ROOT, os.environ.get('FDD_PHONE_OUT', 'Pye-sdr-phone-list.csv'))

NOT_FOOD = re.compile(
    r'keller williams|realty|swim school|metal supermarket|redline|biosweep|'
    r'designery|cookie cutters|athletic|fitness|gym|salon|spa|auto|tutor|'
    r'learning|massage|dental|insur|home ?care|senior|pet|lawn|roof|storage|'
    r'travel|wyndham|wingate|hotel|clean', re.I)

DIRECT = ('signed_not_open', 'developers')
SCREEN = os.path.join(ROOT, 'data', 'fdd', 'fdd_brand_screen.csv')

# What the number in each Item 20 table actually is, said plainly, because
# an SDR dialling without knowing this wastes the call.
WHAT_IT_IS = {
    'signed_not_open': 'opening a store, no outlet yet so this is their own line',
    'developers':      'area developer, their own line',
    'operating':       'an outlet they run, so this rings a counter',
    'transfers':       'an outlet that changed hands, line may be the operator or the store',
    'ceased':          'LEFT THE BRAND - do not call',
}


def filing_years():
    """brand -> the year of the filing the rows were read out of."""
    out = {}
    if not os.path.exists(SCREEN):
        return out
    for r in csv.DictReader(io.open(SCREEN, encoding='utf-8-sig')):
        b = (r.get('brand') or '').strip().upper()
        if b and (r.get('fdd_year') or '').strip():
            out[b] = r['fdd_year'].strip()
    return out


def digits(s):
    return re.sub(r'\D', '', s or '')


def pretty(d):
    return '(%s) %s-%s' % (d[-10:-7], d[-7:-4], d[-4:]) if len(d) >= 10 else ''


def nice_brand(b):
    b = re.sub(r'\s+', ' ', (b or '').strip())
    b = re.sub(r'\s*(FRANCHISE|FRANCHISING|LLC|INC|CORP)\.?$', '', b, flags=re.I)
    return b.title() if b.isupper() else b


# A franchisor's own switchboard is not a franchisee. Only the number itself
# decides this: an early version also matched on text and threw out
# "Trident DD-NC LLC 70 Wolff Ave Edison NJ 8837", a real operator, because
# of digits in the zip.
TOLLFREE = {'800', '833', '844', '855', '866', '877', '888'}
CORPORATE = re.compile(r'toll.?free|consumer affairs|customer (service|care)',
                       re.I)

# The line holds, in this order and not always all of them: an optional store
# number, the contact (a person or the holding company), the street, the city,
# the state, a zip, the phone, and sometimes an email.
CONTACT = re.compile(r'^\s*(?:\d{3,6}\s+)?'          # store number, if any
                     r'([A-Z][A-Za-z.\'&,\- ]{3,60}?)'  # the contact
                     r'\s+\d')                        # the street number
CITY_ST = re.compile(r'([A-Za-z.\' ]{3,28}),?\s+'
                     r'([A-Z]{2}|Alabama|Alaska|Arizona|Arkansas|California|'
                     r'Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|'
                     r'Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|'
                     r'Maine|Maryland|Massachusetts|Michigan|Minnesota|'
                     r'Mississippi|Missouri|Montana|Nebraska|Nevada|Ohio|'
                     r'Oklahoma|Oregon|Pennsylvania|Tennessee|Texas|Utah|'
                     r'Vermont|Virginia|Washington|Wisconsin|Wyoming)\s+\d{4,5}')
EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]{2,}')


def is_corporate(r):
    d = digits(r.get('phone'))[-10:]
    return (len(d) == 10 and d[:3] in TOLLFREE) or bool(
        CORPORATE.search(r.get('line') or ''))


def parse(line):
    """Pull the contact, the town and an email out of one filing line."""
    line = re.sub(r'\s+', ' ', line or '').strip()
    m = CONTACT.match(line)
    contact = m.group(1).strip(' ,') if m else ''
    # A street name caught instead of a person reads as a false contact.
    if re.search(r'\b(st|street|ave|avenue|rd|road|blvd|hwy|drive|dr|lane|'
                 r'way|suite|ste)\b\.?$', contact, re.I):
        contact = ''
    c = CITY_ST.search(line)
    town = '%s, %s' % (c.group(1).strip(' ,'), c.group(2)) if c else ''
    e = EMAIL.search(line)
    return contact, town, (e.group(0) if e else '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--all-tables', action='store_true',
                    help='include operating outlets too')
    ap.add_argument('--all', action='store_true',
                    help='every table, every number we hold')
    a = ap.parse_args()

    rows = list(csv.DictReader(io.open(SRC, encoding='utf-8-sig')))
    if a.all:
        kinds = tuple(WHAT_IT_IS)
    else:
        kinds = DIRECT + (('operating',) if a.all_tables else ())
    years = filing_years()
    live = [r for r in rows
            if r.get('kind') in kinds
            and len(digits(r.get('phone'))) >= 10
            and not NOT_FOOD.search(r.get('brand') or '')]

    # One row per number. The same operator is listed against every outlet
    # they have signed for, and an SDR should get one call, not six.
    #
    # Grouped in one pass. Counting the duplicates by rescanning `live` for
    # every number was O(n^2), fine on 375 rows and hopeless on 28,649: the
    # full run simply never finished.
    by_number = collections.defaultdict(list)
    for r in live:
        by_number[digits(r['phone'])[-10:]].append(r)

    best = {}
    for d, group in by_number.items():
        # a direct line beats an outlet's line when both carry the number
        best[d] = min(group, key=lambda x: 0 if x.get('kind') in DIRECT else 1)

    out, dropped = [], 0
    for d, r in best.items():
        if is_corporate(r):
            dropped += 1
            continue
        same = by_number[d]
        contact, _town, mail = parse(r.get('line'))
        # the row's own email column is better than one scraped out of the line
        mail = (r.get('email') or '').strip() or mail
        out.append({
            'phone': pretty(d),
            'contact': contact,
            'brand': nice_brand(r.get('brand')),
            'state': (r.get('state') or '').strip(),
            'email': mail,
            'kind': WHAT_IT_IS.get(r.get('kind'), r.get('kind') or ''),
            'filing_year': years.get((r.get('brand') or '').strip().upper(), ''),
            'rows_for_this_number': len(same),
            'source': 'Item 20, %s franchise filing%s'
                      % (nice_brand(r.get('brand')),
                         ' (%s)' % years.get((r.get('brand') or '').strip().upper(), '')
                         if years.get((r.get('brand') or '').strip().upper()) else ''),
            'filing_line': (r.get('line') or '')[:140],
        })
    if dropped:
        print('dropped %d corporate / toll-free numbers' % dropped)
    ORDER = {v: i for i, v in enumerate(WHAT_IT_IS.values())}
    out.sort(key=lambda x: (ORDER.get(x['kind'], 9), not x['contact'],
                            x['brand'], x['state']))

    direct = [x for x in out if 'own line' in x['kind']]
    print('numbers for operators OPENING a store : %d' % len(direct))
    if a.all_tables:
        print('existing outlet lines (front desks)   : %d'
              % (len(out) - len(direct)))
    print()
    print('%-22s %5s' % ('brand', 'count'))
    for k, n in collections.Counter(x['brand'] for x in direct).most_common(12):
        print('   %-24s %4d' % (k[:24], n))
    print()
    print('states covered: %d' % len({x['state'] for x in direct if x['state']}))

    if not a.write:
        print('\nnothing written. pass --write.')
        return
    # opening_in and other_towns were dropped on 2026-10-20. The filing
    # lines put the street before the city with no separator, so the parse
    # produced "South Troy, AL" out of "US 231 South Troy AL" and
    # "Dr Martin Luther Lit" out of a street name. A wrong town in an SDR's
    # hand is worse than no town; the whole line is in filing_line and the
    # state column comes from the filing itself, not from parsing.
    cols = ['phone', 'contact', 'brand', 'state', 'email', 'kind',
            'filing_year', 'rows_for_this_number', 'source', 'filing_line']
    # Excel holds a lock on an open file, and a run that dies on that after
    # doing all the work is a waste. Fall back rather than fail.
    path = OUT
    try:
        io.open(path, 'a').close()
    except (IOError, OSError):
        path = OUT.replace('.csv', '-new.csv')
    with io.open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    print('\nwrote %d rows -> %s' % (len(out), path))


if __name__ == '__main__':
    main()
