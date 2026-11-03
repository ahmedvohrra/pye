"""Spike pass 2: of the DNS 'hits', how many domains ACTUALLY belong to the franchisee?
Test: does the homepage mention the brand or the owner's surname?
"""
import csv, re, socket, sys, io, urllib.request, ssl
from concurrent.futures import ThreadPoolExecutor

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

SUFFIX = re.compile(r'\b(llc|l\.l\.c|inc|incorporated|ltd|limited|corp|corporation|co|company|group|holdings|enterprises|ventures|management|mgmt)\b', re.I)

def candidates(company):
    base = re.sub(r'[^a-z0-9 ]', ' ', company.lower()); words = base.split()
    stripped = [w for w in words if not SUFFIX.fullmatch(w)]
    outs = []
    for parts in (stripped, words):
        if not parts: continue
        j = ''.join(parts)
        if j: outs += [j + '.com', j + '.net']
        if len(parts) > 1:
            a = ''.join(p[0] for p in parts)
            if len(a) >= 3: outs.append(a + '.com')
        outs.append(parts[0] + '.com')
    seen, uniq = set(), []
    for o in outs:
        if o not in seen and 4 < len(o) < 40: seen.add(o); uniq.append(o)
    return uniq[:3]

def fetch(d):
    for scheme in ('https', 'http'):
        try:
            req = urllib.request.Request(f'{scheme}://{d}', headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5, context=ctx) as r:
                return r.read(120000).decode('utf-8', 'ignore').lower()
        except Exception:
            continue
    return ''

def check(row):
    comp, last = row['company_name'], row['last_name'].lower()
    for d in candidates(comp):
        try:
            socket.setdefaulttimeout(4); socket.gethostbyname(d)
        except Exception:
            continue
        html = fetch(d)
        if not html:
            return (comp, d, 'DNS only, no site')
        brand = 'jersey mike' in html
        owner = len(last) > 3 and last in html
        if brand or owner:
            return (comp, d, 'REAL: ' + ('brand' if brand else '') + ('+owner' if owner else ''))
        return (comp, d, 'WRONG COMPANY')
    return (comp, None, 'no domain')

src = r'C:\Users\muhammad.ahmed6\projects\gtm\pye\data\enrich_jerseymikes_TEST_50.csv'
rows = list(csv.DictReader(open(src, encoding='utf-8-sig')))[:20]
with ThreadPoolExecutor(max_workers=25) as ex:
    res = list(ex.map(check, rows))

from collections import Counter
tally = Counter(r[2].split(':')[0] for r in res)
print(f'Rows: {len(rows)}\n')
for k, v in tally.most_common():
    print(f'  {v:>3}  {k}')
print('\n--- verified real matches ---')
for c, d, s in res:
    if s.startswith('REAL'):
        print(f'  {c[:42]:<42} -> {d}   ({s})')
