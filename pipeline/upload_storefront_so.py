"""Upload MillionVerifier-ok storefront leads to the SO campaign (Ahmed, 2026-11-21).

Input: build/storefront_verified_ok.csv (storefront_leads.py candidates that
passed live HubSpot and verified 'ok'). Cleans the business name, because it
goes into the subject line ("{{Restaurant}}'s {{POS}} setup"):
  - drops rows whose "name" is just the city
  - Title Case for ALL CAPS names
  - drops branch suffixes like "- Denver" or "(Mass Ave)"
Uploads with skip_if_in_workspace, so anyone already in Instantly is left
alone. Records every row in data/locations/pos_storefront_leads.csv so the
master knows them, and writes build/storefront_uploaded_<date>.csv.

  python pipeline/upload_storefront_so.py          # dry run
  python pipeline/upload_storefront_so.py --go
"""
import csv
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402

SRC = os.path.join(ROOT, 'build', 'storefront_verified_ok.csv')
LOC = os.path.join(ROOT, 'data', 'locations', 'pos_storefront_leads.csv')
CAMPAIGN = 'Pye SO-spoton-skytab no-name'
PROOF = '30 Burgers runs Pye in all seventeen of their restaurants.'
SMALL = {'and', 'of', 'the', 'n', 'on', 'a', 'de', 'la', 'el', 'y', 'at', 'by'}


def clean(name, city):
    n = re.sub(r'\s*\([^)]*\)\s*$', '', name).strip()
    n = re.sub(r'\s*[-–]\s*[A-Z][\w .]*$', '', n).strip() if re.search(r'\s[-–]\s?\w', n) else n
    if n.isupper():
        words = n.lower().split()
        n = ' '.join(w if (i and w in SMALL) else w.capitalize() for i, w in enumerate(words))
        n = re.sub(r"'S\b", "'s", n)
    if not n or n.lower() == city.lower() or len(n) < 3:
        return ''
    return n


def main():
    go = '--go' in sys.argv
    rows = list(csv.DictReader(open(SRC, encoding='utf-8')))
    out = []
    for r in rows:
        name = clean(r['restaurant'], r['city'])
        if not name:
            print('drop (name is the city or empty):', r['restaurant'], r['city'])
            continue
        pos = 'SkyTab' if 'SkyTab' in r['pos_vendor'] else 'SpotOn'
        out.append(dict(r, restaurant=name, pos_short=pos))
    print('%d of %d to upload to %s' % (len(out), len(rows), CAMPAIGN))
    for o in out[:12]:
        print('  %-40s %-7s %s, %s' % (o['restaurant'], o['pos_short'], o['city'], o['state']))
    if not go:
        return
    camp = next(c for c in paged('/api/v2/campaigns') if c['name'] == CAMPAIGN)
    added = skipped = failed = 0
    log = []
    for o in out:
        r = api('POST', '/api/v2/leads', {
            'campaign': camp['id'], 'email': o['email'], 'company_name': o['restaurant'],
            'website': o['website'], 'skip_if_in_workspace': True,
            'custom_variables': {'POS': o['pos_short'], 'Restaurant': o['restaurant'], 'Proof': PROOF}})
        if '_error' in r:
            failed += 1
            status = 'failed: %s' % str(r.get('_error'))[:80]
        elif not r.get('id'):
            skipped += 1
            status = 'skipped (already in workspace)'
        else:
            added += 1
            status = 'added'
        log.append({'email': o['email'], 'restaurant': o['restaurant'], 'pos': o['pos_short'],
                    'city': o['city'], 'state': o['state'], 'status': status})
    path = os.path.join(ROOT, 'build', 'storefront_uploaded_%s.csv' % dt.date.today())
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(log[0].keys()))
        w.writeheader()
        w.writerows(log)
    have = {x['email'].lower() for x in csv.DictReader(open(LOC, encoding='utf-8'))}
    with open(LOC, 'a', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        for o in out:
            if o['email'].lower() not in have:
                w.writerow([o['email'], o['source'], o['restaurant'], o['city'], o['state'],
                            o['website'], o['pos_vendor'], o['pos_evidence'][:300], 'verified_ok'])
    print('added %d, skipped %d, failed %d -> %s' % (added, skipped, failed, path))


if __name__ == '__main__':
    main()
