"""Turn freshly extracted FDD rows into candidate D leads for Ahmed to approve.

After fdd_new_filings.py --apply, fdd_screen_batch.py and
fdd_extract_batch.py, new rows sit in data/fdd/fdd_item20_all.csv. This picks
the contactable ones (signed_not_open, developers, transfers: the three kinds
already in fdd_all_leads.csv), drops addresses we hold or must not mail, and
checks live HubSpot with Ahmed's quiet rule. It does NOT append to
fdd_all_leads.csv: merging, verifying (MillionVerifier credits) and uploading
need Ahmed's yes.

  python pipeline/fdd_new_leads.py --brands-from build/reports/fdd-new-2026-11-21.csv
Writes build/reports/fdd-leads-<date>.csv in the fdd_all_leads.csv columns
plus a hubspot column.
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import storefront_leads as SL                                # noqa: E402  (held(), hubspot())
import hubspot_age as HA                                     # noqa: E402

ITEM20 = os.path.join(ROOT, 'data', 'fdd', 'fdd_item20_all.csv')
LEADS = os.path.join(ROOT, 'data', 'fdd', 'fdd_all_leads.csv')
KINDS = ('signed_not_open', 'developers', 'transfers')
COLS = ['brand', 'kind', 'sequence', 'state', 'first_name', 'last_name', 'contact_name',
        'email', 'phone', 'new_stores_opening', 'opening_cities', 'source_line', 'hubspot']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--brands-from', required=True, help='an fdd-new-<date>.csv report')
    a = ap.parse_args()
    import fdd_new_filings as FN
    # second gate: a brand already let into the universe can still be a gym or
    # a trampoline park (2026-11-21: 55 of 57 "leads" were), so check again
    brands = {r['brand'].strip().upper() for r in csv.DictReader(open(a.brands_from, encoding='utf-8'))
              if r['status'] == 'new brand'
              and not FN.NOT_FOOD.search(r['brand'] + ' ' + r.get('franchisor', ''))}
    have_e, _ = SL.held()
    have_e |= {(r.get('email') or '').strip().lower()
               for r in csv.DictReader(open(LEADS, encoding='utf-8'))}
    out, seen = [], set()
    for r in csv.DictReader(open(ITEM20, encoding='utf-8')):
        e = (r.get('email') or '').strip().lower()
        if r['brand'].strip().upper() not in brands or r['kind'] not in KINDS or not e:
            continue
        if e in have_e or e in seen:
            continue
        seen.add(e)
        line = r.get('line') or ''
        # the person's name is not parsed here; source_line keeps the whole
        # Item 20 line so the merge step (or a person) can read it
        out.append({'brand': r['brand'], 'kind': r['kind'], 'sequence': 'D - opening a location',
                    'state': r.get('state', ''), 'first_name': '', 'last_name': '',
                    'contact_name': '', 'email': e, 'phone': '',
                    'new_stores_opening': '', 'opening_cities': '',
                    'source_line': re.sub(r'\s+', ' ', line)[:300]})
    hs = SL.hubspot([o['email'] for o in out]) if out else {}
    for o in out:
        h = hs.get(o['email'])
        o['hubspot'] = '' if not h else '%s, deals %s, last %s, %s' % (
            h['lifecyclestage'] or 'blank', h['deals'], h['last_touch'],
            'quiet' if HA.quiet(o['email'], {o['email']: h}) else 'BLOCKED')
    path = os.path.join(ROOT, 'build', 'reports', 'fdd-leads-%s.csv' % dt.date.today().isoformat())
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(out)
    ok = sum(1 for o in out if 'BLOCKED' not in o['hubspot'])
    print('%d new FDD contacts from %d new brands, %d mailable after HubSpot -> %s'
          % (len(out), len(brands), ok, path))


if __name__ == '__main__':
    main()
