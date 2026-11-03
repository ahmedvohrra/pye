"""Re-read sites that have an email but no real POS yet, looking for Shift4/SpotOn.

Jegil accepts single-location restaurants only on Shift4 or SpotOn, so every hit
here is a row that can be sent. Only sites without a high-confidence POS are
read: a Toast site is not also on Harbortouch.

Uses as_completed with a hard timeout, because a site whose DNS hangs blocks a
worker forever and stalled a full scan once already.
"""
import csv, os, sys, collections
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pos_detect as P

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
WANT = {'SkyTab', 'Harbortouch', 'POSitouch', 'Restaurant Manager',
        'Future POS', 'Shift4', 'SpotOn'}

sites = {}
for fn in sorted(os.listdir(os.path.join(ROOT, 'data', 'raw'))):
    if not fn.endswith('_pos.csv'):
        continue
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'raw', fn), encoding='utf-8-sig')):
        has_mail = (r.get('rest_email') or r.get('email') or '').strip()
        if r.get('website') and has_mail and r.get('pos_confidence') != 'high':
            sites[r['website']] = r
print('%d sites to read' % len(sites), flush=True)

out = os.path.join(ROOT, 'data', 'locations', 'shift4_hits.csv')
hits, done = [], 0
ex = cf.ThreadPoolExecutor(24)
futs = {ex.submit(lambda u: (u, P.detect(P.fetch(u, timeout=6, deadline=15))), u): u for u in sites}
try:
    for f in cf.as_completed(futs, timeout=2400):
        done += 1
        try:
            u, (v, c, ev, allv) = f.result()
        except Exception:
            continue
        found = set((allv or '').split('|')) & WANT
        if found:
            hits.append({'website': u, 'pos_vendor': sorted(found)[0],
                         'pos_all': allv, 'pos_evidence': ev})
        if done % 300 == 0:
            print('  %d/%d read, %d Shift4/SpotOn' % (done, len(sites), len(hits)), flush=True)
except cf.TimeoutError:
    print('stopped at the time limit, %d unread' % (len(sites) - done), flush=True)
ex.shutdown(wait=False, cancel_futures=True)

with open(out, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=['website', 'pos_vendor', 'pos_all', 'pos_evidence'])
    w.writeheader(); w.writerows(hits)
print('\n%d read, %d hits -> %s' % (done, len(hits), out))
print(collections.Counter(h['pos_vendor'] for h in hits).most_common())
os._exit(0)
