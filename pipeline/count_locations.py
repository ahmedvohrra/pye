"""Count an operator's locations from its own website.

Jegil's rule makes location count decide whether most rows live: Toast and every
non-Shift4 POS only qualify at 3+ locations. `units_seen` only counts inside our
11 metros, so it can miss a real 3-location operator.

Method: read the homepage and up to four of the site's own location-ish links,
and count DISTINCT US street addresses (number + street ... STATE 12345). The
addresses found are saved, so every count can be checked by eye.

A count here can overstate (a catering address, a commissary, a sister brand's
footer) as well as understate (locations loaded by JavaScript). The evidence
column is there for exactly that reason.

Only rows that currently FAIL the ICP rule are read -- nothing that already
passes needs a count.
"""
import csv, os, re, sys, collections
import concurrent.futures as cf
from urllib.parse import urljoin, urlparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pos_detect as P

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ADDR = re.compile(
    r'\b(\d{2,6})\s+([A-Z0-9][A-Za-z0-9.\' ]{2,40}?)\s*,?\s*(?:(?:Suite|Ste|Unit|#)\s*[\w-]+\s*,?\s*)?'
    r'([A-Z][A-Za-z. ]{2,25}),?\s+(A[LKZR]|C[AOT]|DE|DC|FL|GA|HI|I[DLNA]|K[SY]|LA|'
    r'M[EDAINSOT]|N[EVHJMYCD]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[TA]|W[AVIY])\s+(\d{5})\b')
LOCWORD = re.compile(r'locat|find.?us|visit|our.?stores|restaurants|stores', re.I)
TAG = re.compile(r'<[^>]+>')


def addresses(html):
    text = ' '.join(TAG.sub(' ', html).split())
    found = {}
    for m in ADDR.finditer(text):
        num, street, _, st, z = m.groups()
        if num.startswith('0'):
            continue                      # "0229 please place" is a form placeholder
        # one location = one street number in one ZIP. The same building is
        # routinely written two ways on one site ("1427 abbot" and "1427 abbot
        # kinney", "bristol st." and "bristol street"), and keying on the street
        # text counted Gjelina's four sites as eight.
        found.setdefault((num, z), '%s %s %s %s' % (num, ' '.join(street.split()[:2]).lower(), st, z))
    return set(found.values())


def count(site):
    if not site.startswith('http'):
        site = 'https://' + site
    home = P.fetch(site, timeout=6, deadline=15)
    if not home:
        return None, ''
    found = addresses(home)
    host = urlparse(site).netloc.replace('www.', '')
    links = []
    for href, text in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.{0,60}?)</a>', home, re.I | re.S):
        u = urljoin(site, href)
        if urlparse(u).netloc.replace('www.', '') == host and \
           (LOCWORD.search(href) or LOCWORD.search(TAG.sub('', text))) and u not in links:
            links.append(u)
    for u in links[:4]:
        found |= addresses(P.fetch(u, timeout=6, deadline=15))
    # dedupe again ACROSS pages. addresses() only dedupes within one page, so
    # "1427 abbot" on the homepage and "1427 abbot kinney" on /locations were
    # still counted as two. Same street number + same ZIP = one location.
    by_key = {}
    for a in sorted(found):
        parts = a.split()
        by_key.setdefault((parts[0], parts[-1]), a)
    uniq = sorted(by_key.values())
    return len(uniq), ' | '.join(uniq[:8])


out = os.path.join(ROOT, 'data', 'locations', 'site_units.csv')
if '--new-only' in sys.argv:
    # Sites that have never been counted. New triggers keep arriving (a POS
    # found in a later pass), and those rows were not in the original run.
    prior = list(csv.DictReader(open(out, encoding='utf-8-sig')))
    keep = {r['website']: r for r in prior}
    seen = {r['website'] for r in prior}
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
            if r.get('icp_verdict', '').startswith('fail') and r.get('website')]
    sites = sorted({r['website'] for r in rows} - seen)
    print('%d sites never counted' % len(sites), flush=True)
elif '--recount' in sys.argv:
    # only sites that reached 3+ can drop across the threshold after the fix
    prior = list(csv.DictReader(open(out, encoding='utf-8-sig')))
    keep = {r['website']: r for r in prior}
    sites = sorted(r['website'] for r in prior if r['units_site'] and int(r['units_site']) >= 3)
    print('recounting %d sites that were at 3+' % len(sites), flush=True)
else:
    keep = {}
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
            if r.get('icp_verdict', '').startswith('fail') and r.get('website')]
    sites = sorted({r['website'] for r in rows})
    print('%d sites behind %d failing rows' % (len(sites), len(rows)), flush=True)

res, done = {}, 0
ex = cf.ThreadPoolExecutor(20)
futs = {ex.submit(count, s): s for s in sites}
try:
    for f in cf.as_completed(futs, timeout=2400):
        done += 1
        s = futs[f]
        try:
            n, ev = f.result()
        except Exception:
            n, ev = None, ''
        res[s] = (n, ev)
        if done % 200 == 0:
            print('  %d/%d, %d at 3+' % (done, len(sites), sum(1 for x in res.values() if (x[0] or 0) >= 3)), flush=True)
except cf.TimeoutError:
    print('stopped at the time limit, %d unread' % (len(sites) - done), flush=True)
ex.shutdown(wait=False, cancel_futures=True)

merged = {k: (v['units_site'], v['address_evidence']) for k, v in keep.items()}
for k, (n, ev) in res.items():
    if n is None and k in merged:
        continue                          # a failed re-fetch keeps the old row
    merged[k] = ('' if n is None else n, ev)
with open(out, 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['website', 'units_site', 'address_evidence'])
    for k, (n, ev) in sorted(merged.items()):
        w.writerow([k, n, ev])
dist = collections.Counter(min(n, 3) if n is not None else 'unread' for n, _ in res.values())
print('\n%d sites counted -> %s' % (len(res), out))
print('0: %s  1: %s  2: %s  3+: %s  unreachable: %s' % (dist[0], dist[1], dist[2], dist[3], dist['unread']))
os._exit(0)
