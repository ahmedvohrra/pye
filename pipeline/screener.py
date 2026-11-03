"""Screen franchise FDDs for directly-usable Item 20 contact data.

Two signals per brand:
  unique_emails  -- franchisee email addresses printed in the Item 20 exhibits
  unique_people  -- distinct human names printed in the Item 20 exhibits
Either one removes the need for paid enrichment.
"""
import fitz, re, json, os, sys, collections

TLD = r'(?:com|net|org|edu|gov|us|co|io|biz|info|me|ca|email|live|aol)'
EMAIL = re.compile(r'[A-Za-z0-9._%+-]{2,40}@[A-Za-z0-9.\n\r-]{2,45}?\.' + TLD + r'(?![A-Za-z0-9-])', re.I)
JUNK = re.compile(r'@(example|domain|yourcompany|email)\.', re.I)
EXHIBIT_HINT = re.compile(
    r'(list of (?:current |former |all )?(?:restaurant |unit |outlet |area )?'
    r'(?:franchisees|developers|operators|licensees|owners)|franchisees who|'
    r'signed .{0,45}agreements|ceased to (?:do business|operate)|transfers|'
    r'outlets? (?:list|as of)|table no\.? ?[1-5])', re.I)
ENTITY = re.compile(r'\b(LLC|L\.L\.C|INC|CORP|LTD|LP|L\.P|COMPANY|ENTERPRISES|HOLDINGS|GROUP|PARTNERS|TRUST|ASSOC)\b', re.I)
NAME = re.compile(r"\b([A-Z][a-zA-Z'\-]{1,18})\s+(?:([A-Z])\.?\s+)?([A-Z][a-zA-Z'\-]{1,22})\b")

_HERE = os.path.dirname(os.path.abspath(__file__))
_G = json.load(open(os.path.join(_HERE, 'name_gazetteer.json')))
GIVEN, SURN = set(_G['given']), set(_G['surnames'])
PLACE = set(json.load(open(os.path.join(_HERE, 'place_tokens.json'))))
STATES = set('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR'.split())
SUFFIX = re.compile(r'^\s{0,3}(St|Street|Rd|Road|Ave|Avenue|Blvd|Boulevard|Dr|Drive|Pkwy|Parkway|Ln|Lane|Hwy|Highway|Way|Ct|Court|Ter|Terrace|Pl|Place|Cir|Circle|Sq|Square|Trl|Trail|Plaza|Mall|Center|Centre|Ste|Suite|Unit|Apt|N|S|E|W|NE|NW|SE|SW)\b', re.I)
HOUSENO = re.compile('\d{2,6}[-\w]*[ \t\u00a0]{1,3}$')
PHONE_RE = re.compile(r'\(?\d{3}\)?[\s.-]?\d{3}[-.\s]\d{4}')

def norm(e):
    return re.sub(r'\s+', '', e).lower().rstrip('.')

def people_in(text):
    out = set()
    for m in NAME.finditer(text):
        first, _mi, last = m.group(1), m.group(2), m.group(3)
        fl, ll = first.lower(), last.lower()
        if fl not in GIVEN or ll not in SURN:
            continue
        if first.upper() in STATES or len(first) < 2:
            continue
        if first.isupper() and last.isupper() and len(first) <= 3:
            continue
        if ENTITY.search(m.group(0)):
            continue
        if fl in PLACE and ll in PLACE:          # "Allen Park", "Alexandria Pike"
            continue
        if SUFFIX.match(text[m.end():m.end() + 14]):   # "Josh Birmingham Parkway"
            continue
        if HOUSENO.search(text[max(0, m.start() - 10):m.start()]):
            continue
        out.add(f'{first} {last}')
    return out

def screen_pdf(path):
    doc = fitz.open(path)
    n = doc.page_count
    start = int(n * 0.30)
    emails = collections.Counter()
    people = collections.Counter()
    exhibit_pages = 0
    for i in range(start, n):
        try:
            t = doc[i].get_text()
        except Exception:
            continue
        if len(t) < 150:
            continue
        isex = bool(EXHIBIT_HINT.search(t))
        if not isex:
            # unheaded continuation pages of a franchisee table
            if len(PHONE_RE.findall(t)) >= 4 and sum(
                    1 for w in re.findall(r'\b[A-Z]{2}\b', t) if w in STATES) >= 4:
                isex = True
        if isex:
            exhibit_pages += 1
            for p in people_in(t):
                people[p] += 1
        for e in EMAIL.findall(t):
            e = norm(e)
            if JUNK.search(e) or len(e) > 60:
                continue
            emails[e] += 1
    doc.close()
    tot = sum(emails.values()) or 1
    bydom = collections.Counter()
    for e, c in emails.items():
        bydom[e.split('@')[1]] += c
    corp = {d for d, c in bydom.items() if c / tot > 0.30 and c > 5}
    clean = {e: c for e, c in emails.items() if e.split('@')[1] not in corp}
    # names appearing on many pages are usually franchisor staff / signatories
    ppl = {p: c for p, c in people.items() if c <= max(4, exhibit_pages * 0.15)}
    return {'pages': n, 'exhibit_pages': exhibit_pages,
            'unique_emails': len(clean), 'unique_people': len(ppl),
            'emails': sorted(clean)[:400], 'people': sorted(ppl)[:400]}

if __name__ == '__main__':
    import csv
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    r = screen_pdf(args[0])
    if '--names-csv' in sys.argv:
        out = sys.argv[sys.argv.index('--names-csv') + 1]
        with open(out, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['first_name', 'last_name', 'full_name'])
            for p_ in r['people']:
                b = p_.split()
                w.writerow([b[0], b[-1], p_])
        print('{} names -> {}'.format(len(r['people']), out))
    print(json.dumps({k: v for k, v in r.items() if k not in ('emails', 'people')}, indent=1))
    print('emails:', r['emails'][:6])
    print('people:', r['people'][:14])
