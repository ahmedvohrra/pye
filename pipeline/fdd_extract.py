"""Pull contactable rows out of an FDD's Item 20 exhibits.

Item 20 is not one table. Franchisors file several, and they are not equal:

  operating-outlet list  every open store, usually entity + store phone.  Weakest.
  signed-not-yet-open    franchisees who signed but have not opened. Often carries
                         a HUMAN name and a DIRECT email. Strongest, and the timing
                         is ideal for a kiosk/POS pitch.
  developer list         multi-unit development agreements = the 4-20 band by
                         definition. Often carries an email.
  transfers / ceased     names and emails of people who just bought or sold a store.

Usage:  python fdd_extract.py <brand query> [-o out.csv]
"""
import argparse, collections, csv, os, re, sys, tempfile, json
import fitz
import cards_lib
import provenance

EMAIL = re.compile(r'[A-Za-z0-9._%+-]{2,40}@[A-Za-z0-9.\n\r-]{2,45}?\.'
                   r'(?:com|net|org|edu|gov|us|co|io|biz|info|me|ca|live|aol)(?![A-Za-z0-9-])', re.I)
PHONE = re.compile(r'(?<![\d-])(?:\(\d{3}\)\s?\d{3}[-.\s]?\d{4}|\b\d{3}[-.]\d{3}[-.]\d{4}\b|\b1[\s-]\d{3}[\s-]\d{3}[\s-]?\d{4}\b)(?![\d-])')
STATES = set('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE '
             'NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR'.split())

TABLE_KINDS = [
    ('signed_not_open', re.compile(r'(signed .{0,60}agreements? but (?:have |has )?not|not yet (?:open|operating)|franchise agreements? but not)', re.I)),
    ('developers',      re.compile(r'list of .{0,30}developers', re.I)),
    # a table title, not the word: contracts say "transfer" on every page, and
    # a bare transfers?\b filed insurers, lawyers and CPAs under transfers
    ('transfers',       re.compile(r'list of .{0,40}transfer|(?:outlets?|franchises?|units?|restaurants?) '
                                   r'(?:that |which )?(?:were |have been |was )?transferred', re.I)),
    # "current and former franchisees" is the outlet list, not the leavers
    ('ceased',          re.compile(r'ceased to (?:do business|operate)|(?<!current and )former .{0,25}franchisees', re.I)),
    # Kahala (Cold Stone, Planet Smoothie) titles it "List of Franchise Owners"
    ('operating',       re.compile(r'list of .{0,30}(?:restaurant |unit |outlet )?franchisees|'
                                   r'list of franchise owners|franchise list as of', re.I)),
]

def classify(text):
    # exhibit titles appear in page headers AND footers, and wrap across lines,
    # so flatten whitespace and scan the whole page. TABLE_KINDS is ordered
    # specific -> generic, so the first match wins.
    flat = ' '.join(text.split())
    for kind, rx in TABLE_KINDS:
        if rx.search(flat):
            return kind
    return None


PROSE = re.compile(r'\bshall\b', re.I)


def is_prose(text):
    """A contract page, not a table. The table kind used to carry forward into
    the agreements filed after Item 20, so their notice and billing addresses
    came out as franchisees."""
    return len(PROSE.findall(text)) >= 2


def norm_email(e):
    return re.sub(r'\s+', '', e).lower().rstrip('.')

def rows_from_page(page, kind, pno):
    """Row-cluster the page, then pull name/email/phone/entity per visual row."""
    words = page.get_text("words")
    if not words:
        return []
    bands = {}
    for w in words:
        key = round((w[1] + w[3]) / 2 / 5)
        bands.setdefault(key, []).append(w)
    out = []
    for key in sorted(bands):
        ws = sorted(bands[key], key=lambda w: w[0])
        line = ' '.join(w[4] for w in ws).replace(' ', ' ')
        if len(line) < 12:
            continue
        em = EMAIL.search(line)
        ph = PHONE.search(line)
        if not (em or ph):
            continue
        st = next((w[4] for w in ws if w[4] in STATES), '')
        out.append({'kind': kind, 'page': pno, 'state': st,
                    'email': norm_email(em.group(0)) if em else '',
                    'phone': ph.group(0) if ph else '',
                    'line': re.sub(r'\s+', ' ', line)[:300]})
    return out

def extract(pdf_path):
    doc = fitz.open(pdf_path)
    start = int(doc.page_count * 0.30)
    kind = None
    rows = []
    for i in range(start, doc.page_count):
        t = doc[i].get_text()
        # classify before the length check: an exhibit title often sits alone
        # on a short cover page (Blaze's "LIST OF CURRENT AND FORMER FRANCHISEES")
        k = classify(t)
        if k:
            kind = k
        elif is_prose(t):
            kind = None
        if len(t) < 150:
            continue
        if kind is None:
            continue
        if not (len(PHONE.findall(t)) >= 3 or '@' in t):
            continue
        rows += rows_from_page(doc[i], kind, i)
    doc.close()
    return rows


FREEMAIL = {'gmail.com', 'yahoo.com', 'hotmail.com', 'aol.com',
            'msn.com', 'outlook.com', 'comcast.net', 'icloud.com',
            'me.com', 'live.com', 'sbcglobal.net', 'verizon.net',
            'bellsouth.net', 'att.net'}


def franchisor_domains(rows, brand):
    """Domains in the email set that are the franchisor, not a franchisee.

    Item 20's signed-not-open table names a franchise development rep beside
    each signing, on the franchisor's own domain. Great Harvest's 2026 filing
    has 10 emails in that table and 6 are @greatharvest.com, so counting them
    as franchisee leads would have us cold emailing the franchisor's staff.
    The 7 Brew operating table did the same with drew.ritger@7brew.com.

    Two tests, because neither alone is enough. A domain whose root echoes the
    brand name is the franchisor's whatever its share, and a domain holding
    most of a filing's emails is the franchisor's even when the name and the
    domain look nothing alike. Freemail is never treated as a franchisor.
    """
    letters = re.sub(r'[^a-z]', '', (brand or '').lower())
    mails = [r['email'].lower() for r in rows if r.get('email')]
    if not mails:
        return set()
    counts = collections.Counter(m.split('@')[-1] for m in mails)
    out = set()
    for dom, n in counts.items():
        if dom in FREEMAIL:
            continue
        root = re.sub(r'[^a-z]', '', dom.rsplit('.', 1)[0])
        if len(root) >= 5 and letters and (root in letters
                                           or letters[:10] in root):
            out.add(dom)
        elif n >= 3 and n >= 0.4 * len(mails):
            out.add(dom)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('brand')
    ap.add_argument('-o', '--out', default=None)
    ap.add_argument('--keep-pdf', action='store_true')
    a = ap.parse_args()

    recs = [r for r in cards_lib.search(franchiseName=a.brand) if r['url']]
    if not recs:
        sys.exit(f'no Clean FDD found for {a.brand!r}')
    recs.sort(key=lambda r: (r['year'], r['doc']), reverse=True)
    rec = recs[0]
    print(f"using: {re.sub(r'[[:space:]]+',' ',rec['brand'])[:60]} | {rec['year']} | {rec['doc']}")

    fd, path = tempfile.mkstemp(suffix='.pdf')
    os.close(fd)
    s = cards_lib.new_session()
    with s.get(rec['url'], timeout=600, stream=True) as r:
        with open(path, 'wb') as f:
            for c in r.iter_content(1 << 16):
                f.write(c)
    try:
        rows = extract(path)
    finally:
        if not a.keep_pdf:
            os.remove(path)

    # tag before writing, or the column reaches the CSV empty
    corp = franchisor_domains(rows, rec.get('brand') or a.brand)
    for r in rows:
        dom = (r.get('email') or '').lower().split('@')[-1]
        r['likely_franchisor'] = 'yes' if r.get('email') and dom in corp else ''
        # The franchisor filed this address in a state disclosure, not the
        # franchisee publishing it, so there is no notice to look for.
        r.update(provenance.stamp(rec['url'], 'fdd_item20:' + r['kind'], 'n/a')
                 if r.get('email') else provenance.blank())

    out = a.out or re.sub(r'[^A-Za-z0-9]+', '_', a.brand).strip('_').lower() + '_item20.csv'
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['kind', 'page', 'state', 'email', 'phone',
                                    'likely_franchisor', 'line']
                           + provenance.COLUMNS)
        w.writeheader()
        w.writerows(rows)

    by = collections.Counter(r['kind'] for r in rows)
    mails = collections.Counter(r['kind'] for r in rows if r['email'])
    print(f'\n{len(rows)} rows -> {out}')
    for k in by:
        print(f'   {k:16s} rows={by[k]:5d}  with email={mails[k]:4d}')
    uniq = {r['email'].lower() for r in rows if r['email']}
    theirs = {e for e in uniq if e.split('@')[-1] in corp}
    print(f'\n   emails found             : {len(uniq)}')
    print(f'   on the franchisor domain : {len(theirs)}  {sorted(corp)}')
    print(f'   franchisee emails        : {len(uniq - theirs)}')

if __name__ == '__main__':
    main()
