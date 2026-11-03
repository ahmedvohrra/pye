"""The Apollo SkyTab list, with what we already know about each row.

Ahmed is asking Jegil what the story is with this list, so the sheet has to
answer the obvious first question before he asks it: are these people new, or
does Pye already have them. 185 of the 197 rows we did not already hold are
already in Jegil's HubSpot, which is why the question is worth asking at all.

One row per person, one status column, sorted so the new ones are at the top.

  python skytab_for_jegil.py -o ../build/SkyTab-list-for-Jegil.xlsx
"""
import argparse
import collections
import csv
import io
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

SRC = [os.path.join(ROOT, 'build', 'apollo-skytab-100.csv'),
       os.path.join(ROOT, 'build', 'apollo-skytab-400.csv')]
FREEMAIL = {'gmail.com', 'yahoo.com', 'hotmail.com', 'aol.com', 'outlook.com',
            'icloud.com', 'me.com', 'comcast.net', 'msn.com', 'live.com',
            'att.net', 'verizon.net', 'sbcglobal.net', 'bellsouth.net',
            'ymail.com', 'frontier.com', 'cox.net', 'usa.com'}

NEW = 'new to both of us'
OURS = 'already on our send list'
HELD = 'we hold it but are not sending it'
HIS = 'already your HubSpot contact'
HIS_CO = 'their company is already in your HubSpot'
ORDER = [NEW, OURS, HELD, HIS_CO, HIS]

HEAD = PatternFill('solid', fgColor='1F3864')
BAND = PatternFill('solid', fgColor='FFF2CC')


def load(path, key=None):
    return list(csv.DictReader(io.open(path, encoding='utf-8-sig')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', default=os.path.join(ROOT, 'build',
                                               'SkyTab-list-for-Jegil.xlsx'))
    a = ap.parse_args()

    master = {}
    for r in load(os.path.join(ROOT, 'master_with_copy.csv')):
        e = (r.get('email') or '').strip().lower()
        if e:
            master[e] = r

    people = {}
    for r in load(os.path.join(ROOT, 'data', 'hubspot_contacts.csv')):
        e = (r.get('email') or '').strip().lower()
        if e:
            people[e] = r
    firms = {}
    for r in load(os.path.join(ROOT, 'data', 'hubspot_companies_raw.csv')):
        d = (r.get('domain') or '').strip().lower().replace('www.', '')
        if d and d not in FREEMAIL:
            firms.setdefault(d, r)

    rows, seen = [], set()
    for f in SRC:
        for r in load(f):
            e = (r.get('Email') or '').strip().lower()
            if not e or e in seen:
                continue
            seen.add(e)
            dom = e.split('@')[-1]
            m = master.get(e)
            hs = people.get(e)
            if m and sendable(m):
                status, detail = OURS, m.get('sequence') or ''
            elif m:
                status, detail = HELD, (m.get('blocked_reason') or '')
            elif hs:
                status = HIS
                detail = '%s, %s, added %s' % (
                    ' '.join(x for x in (hs.get('firstname'),
                                         hs.get('lastname')) if x).strip()
                    or '(no name)',
                    hs.get('lifecyclestage') or '?',
                    (hs.get('createdate') or '')[:10])
            elif dom not in FREEMAIL and dom in firms:
                status = HIS_CO
                co = firms[dom]
                detail = '%s (%s)' % (co.get('name') or dom,
                                      co.get('lifecyclestage') or '?')
            else:
                status, detail = NEW, ''
            rows.append({
                'Status': status,
                'What we know': detail,
                'First name': r.get('First Name') or '',
                'Last name': r.get('Last Name') or '',
                'Title': r.get('Title') or '',
                'Company': r.get('Company Name') or '',
                'Email': r.get('Email') or '',
                'Apollo email status': r.get('Email Status') or '',
                'Website': r.get('Website') or '',
                'City': r.get('City') or '',
                'State': r.get('State') or ''})

    rows.sort(key=lambda d: (ORDER.index(d['Status']), d['Company'].lower()))

    wb = Workbook()
    ws = wb.active
    ws.title = 'SkyTab list'
    cols = list(rows[0].keys())
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = HEAD
        c.alignment = Alignment(vertical='center')
    for d in rows:
        ws.append([d[c] for c in cols])
        if d['Status'] == NEW:
            for c in ws[ws.max_row]:
                c.fill = BAND
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    WIDTH = {'Status': 38, 'What we know': 46, 'Title': 26, 'Company': 30,
             'Email': 34, 'Website': 30, 'Apollo email status': 18}
    for i, c in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(i)].width = WIDTH.get(c, 14)

    s = wb.create_sheet('Summary')
    s.append(['The Apollo SkyTab list, %d people' % len(rows)])
    s.append([])
    s.append(['Status', 'People'])
    n = collections.Counter(d['Status'] for d in rows)
    for k in ORDER:
        if n[k]:
            s.append([k, n[k]])
    s.append([])
    s.append(['Read it this way:'])
    for line in (
            '%d of the %d are already in Pye\'s HubSpot, as the contact or '
            'as the company.' % (n[HIS] + n[HIS_CO], len(rows)),
            '%d are already on the outbound send list.' % n[OURS],
            '%d we hold but do not send, for the reason in column B.' % n[HELD],
            'Which leaves %d nobody has.' % n[NEW],
            '',
            'The question for Jegil: what is this list, and has anyone '
            'worked it?'):
        s.append([line])
    for c in s['A']:
        c.alignment = Alignment(wrap_text=False)
    s['A1'].font = Font(bold=True, size=13)
    s.column_dimensions['A'].width = 86
    s.column_dimensions['B'].width = 10

    wb.save(a.o)
    print('%d people -> %s' % (len(rows), a.o))
    for k in ORDER:
        if n[k]:
            print('   %-44s %d' % (k, n[k]))


if __name__ == '__main__':
    main()
