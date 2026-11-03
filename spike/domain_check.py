"""Spike: do these franchisee LLCs have resolvable web domains at all?
Free DNS-only test. Answers whether domain-based email finders can work on FDD data.
"""
import csv, re, socket, sys, io
from concurrent.futures import ThreadPoolExecutor

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SUFFIX = re.compile(r'\b(llc|l\.l\.c|inc|incorporated|ltd|limited|corp|corporation|co|company|group|holdings|enterprises|ventures|management|mgmt)\b', re.I)

def candidates(company):
    base = re.sub(r'[^a-z0-9 ]', ' ', company.lower())
    words = base.split()
    stripped = [w for w in words if not SUFFIX.fullmatch(w)]
    outs = []
    for parts in (stripped, words):
        if not parts:
            continue
        joined = ''.join(parts)
        if joined:
            outs += [joined + '.com', joined + '.net']
        if len(parts) > 1:
            acro = ''.join(p[0] for p in parts)
            if len(acro) >= 3:
                outs.append(acro + '.com')
        outs.append(parts[0] + '.com')
    seen, uniq = set(), []
    for o in outs:
        if o not in seen and 4 < len(o) < 40:
            seen.add(o); uniq.append(o)
    return uniq[:6]

def resolves(d):
    try:
        socket.setdefaulttimeout(4)
        socket.gethostbyname(d)
        return True
    except Exception:
        return False

def check(row):
    comp = row['company_name']
    for d in candidates(comp):
        if resolves(d):
            return (comp, d)
    return (comp, None)

src = r'C:\Users\muhammad.ahmed6\projects\gtm\pye\data\enrich_jerseymikes_TEST_50.csv'
rows = list(csv.DictReader(open(src, encoding='utf-8-sig')))
print(f'Rows tested: {len(rows)}\n')

with ThreadPoolExecutor(max_workers=20) as ex:
    results = list(ex.map(check, rows))

hits = [(c, d) for c, d in results if d]
print(f'LLC name resolved to a live domain: {len(hits)}/{len(rows)}  ({100*len(hits)//len(rows)}%)\n')
for c, d in hits:
    print(f'  HIT  {c[:45]:<45} -> {d}')
print()
misses = [c for c, d in results if not d]
print(f'No domain found ({len(misses)}). First 10:')
for c in misses[:10]:
    print(f'  MISS {c}')
