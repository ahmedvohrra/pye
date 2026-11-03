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
import argparse, csv, os, re, sys, tempfile, json
import fitz
import cards_lib

EMAIL = re.compile(r'[A-Za-z0-9._%+-]{2,40}@[A-Za-z0-9.\n\r-]{2,45}?\.'
                   r'(?:com|net|org|edu|gov|us|co|io|biz|info|me|ca|live|aol)(?![A-Za-z0-9-])', re.I)
PHONE = re.compile(r'(?<![\d-])(?:\(\d{3}\)\s?\d{3}[-.\s]?\d{4}|\d{3}[-.]\d{3}[-.]\d{4}|1[\s-]\d{3}[\s-]\d{3}[\s-]?\d{4})(?![\d-])')
STATES = set('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE '
             'NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR'.split())

TABLE_KINDS = [
    ('signed_not_open', re.compile(r'(signed .{0,60}agreements? but (?:have |has )?not|not yet (?:open|operating)|franchise agreements? but not)', re.I)),
    ('developers',      re.compile(r'list of .{0,30}developers', re.I)),
    ('transfers',       re.compile(r'transfers?\b', re.I)),
    ('ceased',          re.compile(r'ceased to (?:do business|operate)|former .{0,25}franchisees', re.I)),
    ('operating',       re.compile(r'list of .{0,30}(?:restaurant |unit |outlet )?franchisees', re.I)),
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
        if len(t) < 150:
            continue
        k = classify(t)
        if k:
            kind = k
        if kind is None:
            continue
        if not (len(PHONE.findall(t)) >= 3 or '@' in t):
            continue
        rows += rows_from_page(doc[i], kind, i)
    doc.close()
    return rows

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

    out = a.out or re.sub(r'[^A-Za-z0-9]+', '_', a.brand).strip('_').lower() + '_item20.csv'
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['kind', 'page', 'state', 'email', 'phone', 'line'])
        w.writeheader()
        w.writerows(rows)

    import collections
    by = collections.Counter(r['kind'] for r in rows)
    mails = collections.Counter(r['kind'] for r in rows if r['email'])
    print(f'\n{len(rows)} rows -> {out}')
    for k in by:
        print(f'   {k:16s} rows={by[k]:5d}  with email={mails[k]:4d}')
    uniq = {r['email'] for r in rows if r['email']}
    print(f'\n   unique franchisee emails: {len(uniq)}')

if __name__ == '__main__':
    main()
