"""Annotate the SDR phone list with the real operator, a unit count, the POS and an ICP verdict.

Jegil asked two things on WhatsApp (2026-10-21): "How do we know if this list
covers any ICP?" and "Can you tell which POS technology they are using?". This
script answers both on the file we already sent him, and fixes a parse bug that
made the first question unanswerable.

THE PARSE BUG. fdd_phones.py reads the contact off the FRONT of the filing
line, which is right for Burger King:

    Shere Foods, Inc. 1405 West Northern Lights Blvd Anchorage AK ...

and wrong for Dunkin', whose Item 20 puts the operator at the END:

    AL Alabaster 358766 1114 1st St N 35007- (205)624-4880 Bluemont Group, LLC

So all 9,489 Dunkin' rows went out with a contact of "AL Alabaster" instead of
"Bluemont Group, LLC". The operator was in the line the whole time; we were
reading the wrong end of it. Without it there is no way to count how many
stores an operator runs, and the 3+ rule cannot be applied at all.

THE UNIT COUNT. `rows_for_this_number` only groups outlets that share one phone
number, which is why it found just 231 rows at 3+. Grouping by OPERATOR instead
finds 417 Dunkin' and 192 Burger King entities running three or more, because a
multi-unit operator usually has a different number per store.

THE POS. For an independent, pos_detect.py reads the ordering link off the
restaurant's own site. That does not work on a national brand: run against all
38 brand sites it detected only 8, because chains this size build their own app
and never link a vendor's ordering host from the homepage. For these brands the
POS is a corporate decision, documented in trade press, and it is the same in
every store, so it is recorded here per brand with its source.

That turns out to be the real answer to Jegil's question, and it is not the
comfortable one: the two brands that are 86% of this list run an exclusive,
corporate-mandated enterprise POS. Neither is Toast, Shift4 or SpotOn. A
franchisee cannot switch, so `pos_barrier` is carried as its own column rather
than folded into the verdict - a row can pass the 3+ rule and still be
unreachable without the franchisor.

  python sdr_icp_annotate.py
"""
import collections
import csv
import io
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'Pye-sdr-phones-FINAL.csv')
OUT = os.path.join(ROOT, 'Pye-sdr-phones-ICP-POS.csv')

# Brand -> (vendor, who chooses it, how sure we are, the source Jegil can
# check himself).
#
# 'corporate' means the franchisor signed one deal and the operator has no
# say; 'operator' means the store picks its own, so it is a real POS signal.
#
# Confidence is carried separately because the trade press on this is uneven.
# 'high'   a named exclusive agreement, or our own detector reading the live
#          site, both recent.
# 'medium' a named vendor from a credible source, but a few years old.
# 'low'    dated, partial, or the vendor is an ordering layer rather than the
#          POS underneath. Treat as a lead for a conversation, not a fact.
# Anything absent is genuinely unknown and is written as such, never guessed.
BRAND_POS = {
    "Dunkin'": ('NCR (formerly Radiant Systems)', 'corporate', 'medium',
                'Dunkin Brands named Radiant its exclusive US POS provider; '
                'Radiant was bought by NCR in 2011. 80%+ of franchise stores '
                'on one standardised platform; POS refresh rolled out 2019-20. '
                'No report found of a change since.'),
    'Burger King': ('PAR Brink', 'corporate', 'high',
                    'PAR Technology announced an EXCLUSIVE unified POS '
                    'agreement for Burger King traditional restaurants in '
                    'North America, Oct 2023.'),
    'Taco Bell Traditional (Unit)': (
        'Byte by Yum! (formerly Poseidon)', 'corporate', 'high',
        'Yum built its own POS in-house rather than buying one. Rolled out to '
        '1,700 Taco Bell locations by early 2024, rebranded Byte by Yum! in '
        'Feb 2025. Yum owns the whole stack, kiosks included.'),
    "Church's, Church's Chicken and Church's Texas Chicken": (
        'Qu', 'corporate', 'medium',
        "Church's selected Qu as enterprise POS partner for ~1,000 US "
        'locations, 2021.'),
    "Taco John'S": ('Qu', 'corporate', 'medium',
                    "Taco John's deployed Qu as its unified US POS (2022); "
                    'unified platform reported fully deployed May 2026.'),
    # FAT Brands owns all four and runs one co-branded ordering stack on Olo.
    # Worth knowing: they piloted their own self-service kiosk for the cookie
    # cake builder in early 2025, so they are already building what Pye sells.
    'Marble Slab Creamery': (
        'Olo ordering (FAT Brands co-branded platform)', 'corporate', 'medium',
        'FAT Brands launched a co-branded Great American Cookies / Marble Slab '
        'ordering platform built with Olo, incl. Olo Pay. In-store POS vendor '
        'not named. FAT piloted its own self-service kiosk in early 2025.'),
    'Great American Cookies': (
        'Olo ordering (FAT Brands co-branded platform)', 'corporate', 'medium',
        'Same FAT Brands co-branded Olo platform as Marble Slab. In-store POS '
        'vendor not named. FAT piloted its own self-service kiosk in 2025.'),
    'Fatburger': ('unknown (FAT Brands)', 'corporate', 'low',
                  'FAT Brands runs an Olo-based ordering stack across its '
                  'brands; no POS vendor named for Fatburger specifically.'),
    'Outback Steakhouse': (
        'unknown; Ziosk tabletop ordering in use', 'corporate', 'low',
        'No current POS vendor found for Bloomin Brands. A franchisee, Cerca '
        'Trova, runs Ziosk tabletop ordering/payment across 107 Outbacks, '
        'which is a substitute for a counter kiosk in casual dining.'),
    'Bonefish Grill': ('unknown (Bloomin Brands)', 'corporate', 'low',
                       'Same parent as Outback; no POS vendor found.'),
    'Buffalo Wild Wings': (
        'Micros/HSI historically, franchisee optional', 'operator', 'low',
        'BWW renewed with Micros division HSI for COMPANY stores and '
        'franchisees had the OPTION to use it at the negotiated price. The '
        '200th franchise location chose 24-7 Hospitality instead. Both reports '
        'are old, but they show franchisees here pick their own.'),
    "Wetzel'S Pretzels": (
        'unknown, new POS rolled out 2024', 'corporate', 'low',
        "Wetzel's rolled out a new company-wide POS by 2024, vendor not named "
        'publicly. Reported as chosen for compatibility with self-ordering '
        'kiosks and mobile line-busters, so the brand is already kiosk-minded.'),
    'The Melting Pot': ('Toast', 'corporate', 'low',
                        'Melting Pot ran a POS RFP from late 2018 and the '
                        'chosen provider was reported as Toast around 2020. '
                        'Dated, and may have changed since.'),
    'Cold Stone Creamery': (
        'franchisor-approved supplier only', 'corporate', 'high',
        'Cold Stone requires equipment from an approved supplier plus the '
        "franchisor's own processor. Pye is NOT an approved vendor. Jegil "
        'knows this and wants them approached anyway.'),
    # These came from our own detector reading the brand's live site, so the
    # evidence is a URL we captured, not a press release.
    "Fox's Pizza": ('HungerRush', 'corporate', 'high',
                    'detected on foxspizza.com: foxspizza.hungerrush.com/Order'),
    "Pickleman's Gourmet Cafe": ('SpotOn', 'corporate', 'high',
                                 'detected on picklemans.com: order.spoton.com'),
    'The Coffee Bean & Tea Leaf': ('Olo (ordering layer)', 'corporate', 'low',
                                   'detected on coffeebean.com: coffeebean.olo.com. '
                                   'Olo is an ordering layer, the POS under it is unknown.'),
    'Hot Dog On A Stick': ('Olo (ordering layer)', 'corporate', 'low',
                           'detected on hotdogonastick.com: hotdogonastick.olo.com. '
                           'FAT Brands owns this one too.'),
    'Angry Crab Shack': ('DoorDash ordering', 'corporate', 'low',
                         'detected: order.online. Ordering layer only, POS unknown.'),
    "Bennigan's/ Steak and Ale": ('DoorDash ordering', 'corporate', 'low',
                                  'detected: order.online. Ordering layer only.'),
    'Bb.Q Chicken': ('DoorDash ordering', 'corporate', 'low',
                     'detected: bbqchicken.order.online. Ordering layer only.'),
    'Rodizio Grill': ('DoorDash ordering', 'corporate', 'low',
                      'detected: order.online. Ordering layer only.'),
    'Pizzeria Uno & Grill': (
        'Oracle MICROS Simphony Cloud', 'corporate', 'high',
        'Oracle announced Uno Pizzeria & Grill running MICROS Simphony Cloud '
        'POS, Apr 2023. Notable for us: Uno integrates third-party ordering '
        "through Simphony's open API, so the platform is built to be "
        'integrated with rather than closed off.'),
    "Hardee'S (Aa)": (
        'Global Payments (Genius)', 'corporate', 'high',
        'CKE Restaurants named Global Payments its EXCLUSIVE US POS and '
        'in-store payment provider, May 2026, deploying Genius to 2,400+ '
        "corporate and franchise Carl's Jr and Hardee's locations. Replaces "
        'the PAR Brink rollout CKE began in 2021.'),
}

# Brands whose own site we fetched and followed one hop into the ordering or
# menu pages, finding no vendor host at all. This is a different statement
# from "not researched": we looked and the site does not expose it, which for
# a small chain usually means a JavaScript ordering widget. Saying "checked,
# nothing public" keeps us honest without implying we skipped them.
CHECKED_NOT_FOUND = (
    'Barrio Queen Restaurant', 'Dirty Dough Cookies', 'Heart to Home Meals',
    'La Madeleine French Bakery & Cafe',
    "ROSATI'S PIZZA Rosati's Pizza Enterprises,", 'Nautical Bowls',
    'Gregorys Coffee', 'Cookie Advantage',
    "Long John Silver'S Seafood Shops Long John Silver'S, Llc; Long John Silver'S;",
)

# Three sites did not respond at all, which is not the same as checking one
# and finding nothing. 12 rows between them, so not worth chasing, but the
# distinction costs one tuple and keeps the file truthful.
SITE_UNREACHABLE = ('On the Hook Fish and Chips', 'Hurts Donut Company (Unit)',
                    'Supreme Deli')

# Brands with so few rows that researching each one individually costs more
# than the rows are worth. Labelled honestly rather than left looking like an
# oversight; say the word and any of them can be checked.
TAIL_NOT_RESEARCHED = (
    # every brand is now either in BRAND_POS or in CHECKED_NOT_FOUND
)


# How good a fit the BRAND is for a kiosk, as opposed to whether an individual
# row passes the 3+ rule. These are two different questions and Jegil asked
# both: a Burger King operator with 189 stores passes the rule and is still
# hard to sell, because the POS is RBI's decision, not theirs.
#
# Order matters: the first condition that applies wins.
def brand_fit(brand, vendor, chooser, passing_rows, operators):
    v = (vendor or '').lower()
    if any(x in brand.lower() for x in OUT_OF_SCOPE_BRANDS):
        return 'out of scope', 'no counter for a kiosk to stand at'
    if any(s in v for s in SINGLE_OK):
        return 'strong', ('runs %s, which qualifies at any size under our rule'
                          % vendor)
    if 'byte by yum' in v:
        return 'hard', ('Yum built this POS in-house and sells its own kiosks, '
                        'so we would be replacing their own product')
    # The franchisor is already building what we sell. Still worth a call, but
    # the conversation is partnership, not purchase.
    if brand in ('Marble Slab Creamery', 'Great American Cookies', 'Fatburger',
                 'Hot Dog On A Stick', "Wetzel'S Pretzels"):
        return 'hard', ('the franchisor is already piloting its own '
                        'self-ordering kiosks')
    if 'approved supplier' in v:
        return 'hard', 'franchisor requires an approved supplier and Pye is not one'
    if not vendor or vendor in ('not researched', 'unknown'):
        return 'unknown', 'we could not establish the POS for this brand'
    if v.startswith('unknown'):
        return 'unknown', 'POS not established; ' + (vendor or '')
    if 'ordering layer' in v or 'doordash' in v or v.startswith('olo'):
        return 'unknown', ('we only see the ordering layer, the POS '
                           'underneath is unknown')
    if chooser == 'operator':
        return 'possible', 'the operator picks their own POS, so this is a direct sale'
    if passing_rows and operators:
        return 'possible', ('%d qualifying numbers across %d multi-unit operators, '
                            'but the POS is the franchisor\'s decision'
                            % (passing_rows, operators))
    # Not a judgement on the brand, a statement about THIS list. The POS is
    # one we can work with; we simply have no operator here at 3+ outlets, so
    # nothing in these rows clears Jegil's rule. A better unit count could
    # change it, which is why the wording says where the gap actually is.
    return 'no leads here', ('%s is workable, but no operator in our rows runs '
                             '3+ outlets of this brand' % (vendor or 'the POS'))

# Brands where a counter kiosk has nowhere to go, whatever the POS says.
OUT_OF_SCOPE_BRANDS = {
    # Jegil ruled 7 Brew out on 2026-10-20: drive-thru stands with no indoor
    # counter, so there is nothing for a kiosk to stand in.
    '7 brew': 'drive-thru only, no indoor counter for a kiosk',
    # Ace Sushi is the third biggest brand in this file and should not be.
    # Its franchise is a sushi BAR DEPARTMENT inside someone else's
    # supermarket, not a restaurant. The customer pays at the grocery store's
    # own checkout, and resale listings show the store fee already covers the
    # point-of-sale system. So the operator owns neither the storefront nor
    # the POS, and there is no order point for Pye to replace.
    'ace sushi': 'sushi counter inside a supermarket; the store owns the '
                 'checkout and the POS, so there is no order point to replace',
}

SHIFT4 = ('skytab', 'shift4', 'harbortouch', 'positouch', 'restaurant manager',
          'future pos')
SINGLE_OK = SHIFT4 + ('spoton',)
MIN_UNITS = 3

PHONE = re.compile(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}')
# A real operator name, not a leftover fragment. "LLC" and "donuts llc" are
# what the tail parse returns when the filing truncated the name, and counting
# them as one operator would merge 34 unrelated businesses into a fake chain.
STUB = re.compile(r'^(llc|inc|corp|l\.l\.c\.?|ltd|donuts llc|'
                  r'[a-z]{2} [a-z]+|arizona llc)$', re.I)
ENTITY = re.compile(r'\b(llc|l\.l\.c|inc|corp|ltd|company|co|enterprises|'
                    r'holdings|partners|group|restaurants|foods|management)\b', re.I)

# Lines that are not a franchisee at all. 5707 Blue Lagoon Drive is Restaurant
# Brands International's own head office in Miami, so those rows are BK staff.
NOT_A_PROSPECT = [
    (re.compile(r'5707 Blue Lagoon', re.I), 'franchisor head office, not an operator'),
    (re.compile(r'130 King Street West|Toronto, Ontario|\bCanada\b', re.I),
     'not a US location'),
    (re.compile(r'army air force|exchange services|\baafes\b', re.I),
     'military exchange concession, not a standard franchisee'),
]


def tail_operator(line):
    """Dunkin' puts the operator after the phone number. Read it from there."""
    m = None
    for m in PHONE.finditer(line or ''):
        pass                                  # we want the LAST phone on the line
    if not m:
        return ''
    t = re.sub(r'\s+', ' ', line[m.end():]).strip(' .,-')
    t = re.sub(r'^\d{3,6}\s+', '', t)         # a store number can follow the phone
    t = re.sub(r'\s+\d{3,6}$', '', t)
    return t


def operator_of(r):
    """The operating entity, read off whichever end of the line carries it."""
    front = re.sub(r'\s+', ' ', (r.get('contact') or '')).strip()
    tail = tail_operator(r.get('filing_line'))
    # A front contact of "AL Alabaster" is a state-and-city fragment, never a
    # business. Prefer the tail whenever the front looks like one and the tail
    # looks like a company.
    front_is_geo = bool(re.match(r'^[A-Z]{2} [A-Z][a-z]', front))
    if front_is_geo and ENTITY.search(tail):
        return tail
    if not front and tail:
        return tail
    return front


def main():
    rows = list(csv.DictReader(io.open(SRC, encoding='utf-8-sig')))

    for r in rows:
        r['operator'] = operator_of(r)

    # Count outlets per operator WITHIN a brand. The same family name across
    # two brands is two different businesses.
    def key(r):
        return (r['brand'], re.sub(r'[^a-z0-9]', '', r['operator'].lower()))

    counts = collections.Counter(
        key(r) for r in rows
        if len(r['operator']) >= 4 and not STUB.match(r['operator'].strip()))

    band = collections.Counter()
    for r in rows:
        n = counts.get(key(r), 0)
        stub = STUB.match(r['operator'].strip() or 'x')
        r['operator_outlets'] = n if n else ''
        # A one-word operator is usually a surname the filing gave on its own,
        # e.g. "Velarde" against 178 Burger Kings across Iowa and Illinois.
        # That is very likely one franchisee group, but the filing does not say
        # so, and grouping on a surname is exactly how unrelated businesses get
        # merged into a chain that does not exist. Counted, but labelled.
        loose = (n >= MIN_UNITS and len(r['operator'].split()) == 1
                 and not ENTITY.search(r['operator']))
        r['operator_outlets_note'] = (
            'name truncated in the filing, cannot be counted' if stub
            else 'grouped on a surname only, verify these are one company' if loose
            else '' if n else 'no operator name on this line')

        vendor, chooser, conf, why = BRAND_POS.get(r['brand'], ('', '', '', ''))
        scope_now = any(x in r['brand'].lower() for x in OUT_OF_SCOPE_BRANDS)
        r['pos_vendor'] = vendor or (
            'n/a, brand is out of scope' if scope_now
            else 'not published by the brand' if r['brand'] in CHECKED_NOT_FOUND
            else "the brand's site would not load" if r['brand'] in SITE_UNREACHABLE
            else 'not researched')
        r['pos_confidence'] = conf
        # Three states, and the difference matters. An empty cell previously
        # meant "we never looked", which reads on a spreadsheet as "the
        # operator picks their own POS" - the opposite of the truth for a
        # franchise brand. Say which one it is.
        b = r['brand'].lower()
        v = vendor.lower()
        scope = next((w for x, w in OUT_OF_SCOPE_BRANDS.items() if x in b), '')
        r['pos_barrier'] = (
            'set by the franchisor, operator cannot switch' if chooser == 'corporate'
            else 'the operator picks their own' if chooser == 'operator'
            else 'brand is out of scope, so the POS does not matter' if scope
            else 'we checked the site, it does not publish its POS'
            if r['brand'] in CHECKED_NOT_FOUND
            else 'we tried, the site would not load'
            if r['brand'] in SITE_UNREACHABLE else 'not checked yet')
        r['pos_source'] = why

        # --- the verdict ---
        if scope:
            r['icp_verdict'] = 'out of scope'
            r['icp_reason'] = scope
        elif any(p.search(r.get('filing_line') or '') for p, _ in NOT_A_PROSPECT):
            r['icp_verdict'] = 'not a prospect'
            r['icp_reason'] = next(w for p, w in NOT_A_PROSPECT
                                   if p.search(r['filing_line']))
        elif any(s in v for s in SINGLE_OK):
            r['icp_verdict'] = 'pass'
            r['icp_reason'] = 'runs %s, which qualifies at any size' % vendor
        elif n >= MIN_UNITS:
            r['icp_verdict'] = 'pass'
            r['icp_reason'] = 'operator runs %d outlets of this brand (3+ rule)' % n
        elif stub or not n:
            r['icp_verdict'] = 'unknown'
            r['icp_reason'] = 'cannot count this operator, see operator_outlets_note'
        else:
            r['icp_verdict'] = 'fail'
            r['icp_reason'] = ('operator runs %d outlet(s); needs 3+ or Shift4/SpotOn'
                               % n)
        band[r['icp_verdict']] += 1

    cols = ['phone', 'operator', 'operator_outlets', 'operator_outlets_note',
            'brand', 'state', 'email', 'icp_verdict', 'icp_reason',
            'pos_vendor', 'pos_confidence', 'pos_barrier', 'pos_source',
            'kind', 'status', 'filing_year', 'rows_for_this_number',
            'contact', 'source', 'filing_line']
    order = {'pass': 0, 'unknown': 1, 'fail': 2, 'out of scope': 3,
             'not a prospect': 4}
    rows.sort(key=lambda r: (order[r['icp_verdict']],
                             -(r['operator_outlets'] or 0), r['brand']))

    path = OUT
    try:
        io.open(path, 'a').close()
    except (IOError, OSError):
        path = OUT.replace('.csv', '-new.csv')
    with io.open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    write_brand_sheet(rows)

    for k, n in band.most_common():
        print('%-16s %6d' % (k, n))
    print('\nwrote %d rows -> %s' % (len(rows), path))


def write_brand_sheet(rows):
    """One line per brand: the POS, where it came from, and the ICP verdict.

    Generated from the same annotated rows as the main file so the two can
    never disagree, which is the whole reason it is not maintained by hand.
    The POS evidence sentence is identical on every row of a brand, and
    repeating it 18,781 times was 3.7MB of the same prose, so it lives here.
    """
    out = {}
    for r in rows:
        b = r['brand']
        if b not in out:
            vendor, chooser, conf, why = BRAND_POS.get(b, ('', '', '', ''))
            out[b] = dict(brand=b, numbers=0, qualifying_numbers=0,
                          operators_with_3plus=set(),
                          pos_vendor=r['pos_vendor'],
                          pos_confidence=conf or 'none',
                          who_picks_the_pos=r['pos_barrier'],
                          how_we_know=why or 'n/a',
                          _vendor=vendor, _chooser=chooser)
        o = out[b]
        o['numbers'] += 1
        if r['icp_verdict'] == 'pass':
            o['qualifying_numbers'] += 1
            o['operators_with_3plus'].add(r['operator'].lower())

    final = []
    for o in out.values():
        ops = len(o.pop('operators_with_3plus'))
        fit, note = brand_fit(o['brand'], o.pop('_vendor'), o.pop('_chooser'),
                              o['qualifying_numbers'], ops)
        o['operators_with_3plus'] = ops
        o['icp_fit'] = fit
        o['icp_note'] = note
        final.append(o)

    rank = {'strong': 0, 'possible': 1, 'unknown': 2, 'hard': 3,
            'no leads here': 4, 'out of scope': 5}
    final.sort(key=lambda x: (rank[x['icp_fit']], -x['qualifying_numbers']))

    cols = ['brand', 'icp_fit', 'icp_note', 'numbers', 'qualifying_numbers',
            'operators_with_3plus', 'pos_vendor', 'pos_confidence',
            'who_picks_the_pos', 'how_we_know']
    p = os.path.join(ROOT, 'Pye-POS-sources-by-brand.csv')
    try:
        io.open(p, 'a').close()
    except (IOError, OSError):
        p = p.replace('.csv', '-new.csv')
    with io.open(p, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(final)
    print('\nbrand sheet: %d brands -> %s' % (len(final), os.path.basename(p)))
    for k, n in collections.Counter(x['icp_fit'] for x in final).most_common():
        print('   %-14s %2d brands' % (k, n))


if __name__ == '__main__':
    main()
