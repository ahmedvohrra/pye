"""Call list for Jegil's SDRs (Ahmed, 2026-11-18).

Leads who got every email in their sequence and never replied, with the
business phone taken from the restaurant's OWN website only
(phone_source 'their site (tel)' / 'their site (text)'). Never a number
with no known source, never FDD franchisee phones, never a paid lookup.
See the phone rule in CLAUDE.md.

Skips anyone suppressed, already marked interested, or bounced.
Writes build/sdr_call_list.csv, oldest finished first.

  python pipeline/sdr_call_list.py
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import paged                              # noqa: E402
import runway_report as RR                                   # noqa: E402

OK_SOURCES = ('their site (tel)', 'their site (text)')
OUT = os.path.join(ROOT, 'build', 'sdr_call_list.csv')
ICP = {'SO': 'Single site on SkyTab/SpotOn', 'H-': 'Multi-location (3+ stores)',
       'E-': 'POS-based', 'G-': 'Own online ordering', 'D-': 'Franchisee opening a store',
       'CS': 'Cold Stone franchisee', 'UK': 'UK multi-site', 'CA': 'Canada'}


def fmt_phone(p):
    d = re.sub(r'\D', '', p or '')
    if len(d) == 11 and d.startswith('1'):
        d = d[1:]
    return '(%s) %s-%s' % (d[:3], d[3:6], d[6:]) if len(d) == 10 else ''


def main():
    master = {r['email'].strip().lower(): r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8', errors='ignore'))
        if r.get('email')}
    supp = {r['email'].strip().lower() for r in csv.DictReader(
        open(os.path.join(ROOT, 'data', 'suppress.csv'), encoding='utf-8-sig'))}
    inter = {r['email'].strip().lower() for r in csv.DictReader(
        open(os.path.join(ROOT, 'data', 'interested.csv'), encoding='utf-8-sig'))}
    out, seen_phone = [], set()
    for c in paged('/api/v2/campaigns'):
        if c.get('status') != 1 or c['name'].startswith('ZZ'):
            continue
        short = c['name'].replace('Pye ', '')
        if short.startswith(('CA-', 'UK')):
            continue                                  # US SDRs; UK/Canada not called
        for l in RR.campaign_leads(c['id']):
            e = (l.get('email') or '').strip().lower()
            if l.get('status') != RR.COMPLETED or (l.get('email_reply_count') or 0) > 0:
                continue
            if e in supp or e in inter:
                continue
            m = master.get(e)
            if not m or (m.get('phone_source') or '') not in OK_SOURCES:
                continue
            if (m.get('segment') or '') == 'franchisee' or (m.get('source') or '') == 'fdd':
                continue                              # FDD phones are often personal cells
            ph = fmt_phone(m.get('phone'))
            if not ph or ph in seen_phone:
                continue
            seen_phone.add(ph)
            name = ' '.join(x for x in (m.get('first_name'), m.get('last_name')) if x).strip()
            out.append({
                'business': m.get('restaurant') or l.get('company_name') or '',
                'contact': name, 'title': m.get('title') or '',
                'phone': ph, 'city': m.get('city') or '', 'state': m.get('state') or '',
                'icp': next((v for k, v in ICP.items() if short.startswith(k)), short),
                'pos': m.get('pos_vendor') or '',
                'locations': m.get('unit_count') or m.get('units_seen') or '',
                'website': m.get('website') or '',
                'email': e,
                'last_emailed': (l.get('timestamp_last_contact') or '')[:10],
                'phone_from': m.get('phone_source'),
            })
    out.sort(key=lambda r: r['last_emailed'])
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    import collections
    print('%d leads to call -> %s' % (len(out), OUT))
    print(collections.Counter(r['icp'] for r in out).most_common())


if __name__ == '__main__':
    main()
