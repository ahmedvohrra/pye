"""Flag rows that are not in the United States.

Pye sells to US restaurants. The Birmingham harvest pulled Birmingham, England
instead of Birmingham, Alabama -- Overpass matched the name, and nothing
downstream ever asked which country it landed in. Every one of the 341 raw rows
in that file carries a +44 phone number.

That matters more than a wasted send. A US kiosk pitch arriving at a cafe in the
West Midlands gets marked as spam, and spam complaints are scored against the
sending domain, not the row. A handful of them makes every other email in the
batch land worse.

The rule is: only positive evidence decides. A row is foreign when its phone
carries a foreign dialling prefix or its domain carries a country TLD we do not
sell into. A row is American when its phone is +1 on a US area code or its
address carries a US state and ZIP.

The first version of this file was blunter, and it pulled Brick & Tin -- a real
restaurant on 20th Street North in Birmingham, Alabama -- because "Birmingham"
was on a list of ambiguous city names. Absence of proof is not proof. Rows that
resolve to neither country are marked `review` and left mailable, because
guessing against them costs a real prospect.

Nothing is deleted. A flagged row keeps its data; only its sequence is cleared,
with the reason written down.

  python geo_filter.py ../master_with_copy.csv -o ../master_with_copy.csv
"""
import argparse
import collections
import csv
import re
import urllib.request

# dialling prefixes for places Pye does not sell into
FOREIGN_PHONE = {
    '+44': 'GB', '+353': 'IE', '+61': 'AU', '+64': 'NZ', '+91': 'IN',
    '+49': 'DE', '+33': 'FR', '+52': 'MX', '+65': 'SG', '+971': 'AE',
    '+27': 'ZA', '+63': 'PH', '+60': 'MY', '+39': 'IT', '+34': 'ES',
}

FOREIGN_TLD = {
    'uk': 'GB', 'ie': 'IE', 'au': 'AU', 'nz': 'NZ', 'in': 'IN', 'de': 'DE',
    'fr': 'FR', 'mx': 'MX', 'sg': 'SG', 'ae': 'AE', 'za': 'ZA', 'ph': 'PH',
    'my': 'MY', 'it': 'IT', 'es': 'ES', 'nl': 'NL', 'se': 'SE',
}

# .ca is Canadian, but plenty of US firms hold one. Phone or address decides.
SOFT_TLD = {'ca': 'CA'}

STATES = (r'\b(A[LKZR]|C[AOT]|DE|FL|GA|HI|I[DLNA]|K[SY]|LA|M[EDAINSOT]|'
          r'N[EVHJMYCD]|O[HKR]|P[AR]|RI|S[CD]|T[NX]|UT|V[TA]|W[AVIY]|DC)\s+\d{5}')
US_ADDRESS = re.compile(STATES)

# city names that exist in both countries, so the name alone proves nothing
AMBIGUOUS_CITY = {'birmingham', 'boston', 'manchester', 'cambridge', 'bristol',
                  'richmond', 'windsor', 'london', 'reading', 'oxford',
                  'hamilton', 'kingston', 'lancaster', 'newport', 'plymouth'}

# +1 covers Canada and the Caribbean too, so the area code has to be checked
NON_US_NANP = {
    '204', '226', '236', '249', '250', '263', '289', '306', '343', '354',
    '365', '367', '368', '382', '403', '416', '418', '428', '431', '437',
    '438', '450', '468', '474', '506', '514', '519', '548', '579', '581',
    '584', '587', '604', '613', '639', '647', '672', '683', '705', '709',
    '742', '753', '778', '780', '782', '807', '819', '825', '867', '873',
    '879', '902', '905',                                    # Canada
    '242', '246', '264', '268', '284', '345', '441', '473', '649', '658',
    '664', '721', '758', '767', '784', '809', '829', '849', '868', '869',
    '876',                                                  # Caribbean
}


def digits(s):
    return re.sub(r'\D', '', s or '')


def host_of(value):
    """Hostname out of a bare domain or a full URL, lowercased."""
    v = (value or '').strip().lower()
    v = re.sub(r'^[a-z]+://', '', v).split('/')[0].split('?')[0]
    return v.rstrip('.')


def country_of(row):
    """Return (code, evidence). code is None for US, '?' when unresolved."""
    phone = (row.get('phone') or '').strip()
    flat = phone.replace(' ', '').replace('-', '').replace('(', '')

    for pfx, cc in FOREIGN_PHONE.items():
        if flat.startswith(pfx):
            return cc, 'phone ' + pfx

    if flat.startswith('+1'):
        area = digits(flat)[1:4]
        if area in NON_US_NANP:
            return 'CA/CB', 'phone +1 area ' + area
        if len(area) == 3:
            return None, ''          # a US area code settles it

    # the email domain and the website can disagree: Soi 1268 collects mail at
    # gmail but its site is soi1268.co.uk, and the site is the better evidence
    for field, host in (('domain', host_of(row.get('domain'))),
                        ('website', host_of(row.get('website')))):
        t = host.rsplit('.', 1)[-1] if '.' in host else ''
        if t in FOREIGN_TLD:
            return FOREIGN_TLD[t], field + ' .' + t

    dom = host_of(row.get('domain'))
    tld = dom.rsplit('.', 1)[-1] if '.' in dom else ''

    if US_ADDRESS.search(row.get('address') or ''):
        return None, ''              # a US state and ZIP settles it

    if tld in SOFT_TLD:
        return SOFT_TLD[tld], 'domain .' + tld + ', no US address'

    if (row.get('city') or '').strip().lower() in AMBIGUOUS_CITY:
        return '?', 'city exists in both countries, nothing else to confirm it'

    return None, ''


# Case-sensitive on purpose. The first version upper-cased the page and kept
# script and style text, so a loose postcode pattern matched minified code and
# called four Boston restaurants British. A postcode now needs its space, and
# real pages print it in capitals.
UK_POSTCODE = re.compile(r'\b[A-Z]{1,2}\d[A-Z\d]? \d[A-Z]{2}\b')
# "New England" is the US northeast, and it called a Manchester NH sub shop British
UK_WORDS = re.compile(r'United Kingdom|(?<!New )\bEngland\b|\+44[ (]|'
                      r'\b0121[ -]?\d{3}[ -]?\d{4}\b|West Midlands|'
                      r'\bVAT (No|no|Number|number|Reg|reg)')
# the full state list, not eight states: MA, NH and VA addresses used to count
# as no evidence at all
US_WORDS = re.compile(STATES + r'\b|\bUSA\b|United States')


# sites whose text misleads the check, checked by a human. The row stays
# unresolved, which keeps it mailable without claiming a country.
SITE_SKIP = {
    'nadeaussubs.com': 'site reads as England but the shop is Manchester NH, '
                       'checked by hand 2026-11-04',
}


def page_text(html):
    """Visible text only. Script, style and comments are not an address."""
    html = re.sub(r'(?is)<(script|style|noscript)\b.*?</\1>', ' ', html)
    html = re.sub(r'(?s)<!--.*?-->', ' ', html)
    text = re.sub(r'<[^>]+>', ' ', html)
    # one space everywhere, so "New<br>England" still reads as New England
    text = re.sub(r'&nbsp;|&#160;|\xa0', ' ', text)
    return re.sub(r'\s+', ' ', text)


def resolve_by_site(row, timeout=8):
    """Ask the restaurant's own site which country it is in.

    Only called for rows nothing else could settle. A UK postcode or a +44
    number in the visible text is conclusive; so is a US state and ZIP. A page
    showing both, or neither, stays unresolved, which is the honest answer. The
    matched string goes into the evidence so the call can be checked later.
    """
    url = (row.get('website') or '').strip()
    if not url:
        return None, ''
    if host_of(url).removeprefix('www.') in SITE_SKIP:
        return None, SITE_SKIP[host_of(url).removeprefix('www.')]
    if not url.startswith('http'):
        url = 'http://' + url
    try:
        req = urllib.request.Request(
            url, headers={'User-Agent': 'Mozilla/5.0 (compatible; pye/1.0)'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            html = r.read(400000).decode('utf-8', 'ignore')
    except Exception as e:
        return None, 'site unreachable: {}'.format(type(e).__name__)
    text = page_text(html)
    us = US_WORDS.search(text)
    uk = UK_WORDS.search(text) or UK_POSTCODE.search(text)
    if us and uk:
        return None, 'site shows both: {!r} and {!r}'.format(us.group(0),
                                                           uk.group(0))
    if us:
        return 'US', 'site shows {!r}'.format(us.group(0))
    if uk:
        return 'GB', 'site shows {!r}'.format(uk.group(0))
    return None, 'site gave no country evidence'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='master_geo.csv')
    ap.add_argument('--resolve', action='store_true',
                    help='fetch the website of every unresolved row')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    counts = collections.Counter()
    pulled = 0
    for r in rows:
        r.setdefault('country_flag', '')
        cc, why = country_of(r)
        if not cc:
            continue
        counts[cc] += 1
        r['country_flag'] = '{} ({})'.format(cc, why)
        if cc == '?':
            if a.resolve:
                got, why2 = resolve_by_site(r)
                if got == 'US':
                    r['country_flag'] = 'US ({})'.format(why2)
                    counts['?'] -= 1
                    counts['US'] += 1
                    continue
                if got:
                    cc, why = got, why2
                    counts['?'] -= 1
                    counts[got] += 1
                    r['country_flag'] = '{} ({})'.format(cc, why)
                else:
                    why = why2 or why
            if cc == '?':
                r['country_flag'] = '? ({})'.format(why)
                continue             # unresolved is not the same as foreign
        if r.get('sequence'):
            r['sequence'] = ''
            r['signal'] = ''
            r['mailable'] = 'no'
            r['blocked_reason'] = '; '.join(
                x for x in [r.get('blocked_reason', ''),
                            'not a US restaurant'] if x)
            pulled += 1

    fields = list(rows[0].keys())
    if 'country_flag' not in fields:
        fields.append('country_flag')
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    foreign = sum(n for cc, n in counts.items() if cc not in ('?', 'US'))
    print('{} rows are foreign on positive evidence'.format(foreign))
    for cc, n in counts.most_common():
        label = {'?': 'unresolved, left mailable',
                 'US': 'confirmed American by its own site'}.get(cc, '')
        print('  {:6s} {:4d}  {}'.format(cc, n, label))
    print('{} send-ready rows pulled'.format(pulled))
    print('-> {}'.format(a.out))


if __name__ == '__main__':
    main()
