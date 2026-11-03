"""Build an enrichment-ready operator list from any name-listing FDD.

Handles the Jersey Mike's shape, where each outlet row is:

    * Fred Rosenberg  JM Alaska, LLC  2001 East 88th Ave  Anchorage AK 99507  (907) 563-7777
      ^person         ^entity          ^address            ^city ^st ^zip     ^phone

and rolls the outlets up into OPERATORS, grouped by the named human rather than
by entity. Multi-unit owners register roughly one LLC per store, so grouping by
entity roughly halves the true operator count.

Output columns are exactly what an enricher wants: first_name, last_name,
company_name, city, state, unit_count, phone.

  python fdd_operators.py ../data/jerseymikes_item20.csv --brand "Jersey Mike's" \\
      --min-units 4 --max-units 20 -o ../data/jm_operators.csv
"""
import argparse
import collections
import csv
import re

STATES = set('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE '
             'NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR'.split())
ENT_END = re.compile(r'\b(LLC|L\.L\.C\.?|INC\.?|CORP\.?|CORPORATION|LTD\.?|LP|L\.P\.?|CO\.?|'
                     r'COMPANY|ENTERPRISES|HOLDINGS|GROUP|PARTNERS|PARTNERSHIP)\b\.?', re.I)
PHONE = re.compile(r'\(?\d{3}\)?[\s.-]?\d{3}[-.\s]\d{4}')
ZIP = re.compile(r'\b(\d{5})(?:-\d{4})?\b')
SUFFIXES = {'jr', 'sr', 'ii', 'iii', 'iv', 'v'}
STREETY = {'ave', 'avenue', 'st', 'street', 'rd', 'road', 'blvd', 'boulevard', 'dr',
           'drive', 'pkwy', 'parkway', 'ln', 'lane', 'hwy', 'highway', 'way', 'ct',
           'court', 'ter', 'terrace', 'pl', 'place', 'cir', 'circle', 'sq', 'square',
           'suite', 'ste', 'unit', 'apt', 'bldg', 'plaza', 'mall', 'commons', 'center',
           'centre', 'crossing', 'n', 's', 'e', 'w', 'ne', 'nw', 'se', 'sw'}


def parse(line):
    """Split one outlet row into person / entity / city / state / phone."""
    s = line.strip().lstrip('*').strip()
    ph = PHONE.search(s)
    phone = ph.group(0).strip() if ph else ''
    if ph:
        s = s[:ph.start()]

    # city + state sit just before the zip
    city = state = ''
    z = None
    for z in ZIP.finditer(s):
        pass                                   # last zip on the line
    if z:
        head = s[:z.start()].rstrip()
        m = re.search(r'\b([A-Z]{2})\s*$', head)
        if m and m.group(1) in STATES:
            state = m.group(1)
            head2 = head[:m.start()].rstrip()
            cm = re.search(r"([A-Z][A-Za-z.'-]*(?:\s+[A-Z][A-Za-z.'-]*){0,2})\s*$", head2)
            city = cm.group(1).strip() if cm else ''
            # drop address words that leaked in ("Manchester Rd Ballwin" -> "Ballwin")
            ct = city.split()
            while ct and ct[0].lower().strip('.') in STREETY:
                ct.pop(0)
            for i, t in enumerate(ct):
                if t.lower().strip('.') in STREETY:
                    ct = ct[i + 1:]
                    break
            city = ' '.join(ct)
        s = s[:z.start()]

    # entity runs from the person's name up to and including the legal suffix
    ends = list(ENT_END.finditer(s))
    if not ends:
        return None
    end = ends[0].end()
    left = s[:end]

    # Person is First [M.] Last [Suffix], optionally preceded by an initial
    # ("G. Robert Waldrop IV"). Deliberately NOT greedy: a third full word is
    # almost always the first word of the entity ("Sara Venables Five Star ...").
    pm = re.match(
        r"((?:[A-Z]\.\s+)?"                    # optional leading initial
        r"[A-Z][A-Za-z'\-]+"                    # first name
        r"(?:\s+[A-Z]\.)?"                     # optional middle initial
        r"\s+[A-Z][A-Za-z'\-]+"                # last name
        r"(?:\s+(?:Jr|Sr|II|III|IV|V)\.?)?)"   # optional suffix
        r"\s+(.*)$",
        left.strip())
    if not pm:
        return None
    person, entity = pm.group(1).strip(), pm.group(2).strip(' ,')
    if not entity or ENT_END.search(person):
        return None
    # first/last must skip a leading initial and a trailing suffix, so that
    # "G. Robert Waldrop IV" gives Robert / Waldrop, not G. / IV
    bits = person.split()
    while bits and bits[-1].lower().strip('.') in SUFFIXES:
        bits.pop()
    if len(bits) > 2 and re.fullmatch(r"[A-Z]\.", bits[0]):
        bits = bits[1:]
    if len(bits) < 2:
        return None
    return {'first_name': bits[0], 'last_name': bits[-1], 'contact_name': person,
            'company_name': entity, 'city': city, 'state': state, 'phone': phone}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='operators.csv')
    ap.add_argument('--brand', default='')
    ap.add_argument('--min-units', type=int, default=4)
    ap.add_argument('--max-units', type=int, default=20)
    ap.add_argument('--kinds', default='operating')
    a = ap.parse_args()

    keep = set(a.kinds.split(','))
    rows = [r for r in csv.DictReader(open(a.infile, encoding='utf-8-sig'))
            if r.get('kind') in keep]

    parsed = [p for p in (parse(r['line']) for r in rows) if p]
    print('{} rows in, {} parsed into person + entity ({:.0%})'.format(
        len(rows), len(parsed), len(parsed) / max(1, len(rows))))

    # roll up to operators, keyed on the human
    ops = collections.OrderedDict()
    for p in parsed:
        k = (p['first_name'].lower(), p['last_name'].lower())
        o = ops.setdefault(k, {'first_name': p['first_name'], 'last_name': p['last_name'],
                               'contact_name': p['contact_name'], 'company_name': p['company_name'],
                               'city': p['city'], 'state': p['state'], 'phone': p['phone'],
                               'unit_count': 0, 'entities': set(), 'states': set()})
        o['unit_count'] += 1
        o['entities'].add(p['company_name'])
        if p['state']:
            o['states'].add(p['state'])

    band = [o for o in ops.values() if a.min_units <= o['unit_count'] <= a.max_units]
    band.sort(key=lambda o: -o['unit_count'])

    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['first_name', 'last_name', 'contact_name',
                                          'company_name', 'city', 'state', 'unit_count',
                                          'num_entities', 'phone', 'brand'])
        w.writeheader()
        for o in band:
            w.writerow({'first_name': o['first_name'], 'last_name': o['last_name'],
                        'contact_name': o['contact_name'],
                        'company_name': o['company_name'], 'city': o['city'],
                        'state': o['state'], 'unit_count': o['unit_count'],
                        'num_entities': len(o['entities']), 'phone': o['phone'],
                        'brand': a.brand})

    print('{} distinct operators, {} in the {}-{} unit band -> {}'.format(
        len(ops), len(band), a.min_units, a.max_units, a.out))
    ent = sum(len(o['entities']) for o in ops.values())
    print('grouping by human not entity: {} entities collapse to {} operators'.format(ent, len(ops)))


if __name__ == '__main__':
    main()
