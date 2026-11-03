"""A workbook built for reading, not for storing.

Pye-master.xlsx holds everything about every row, which is the right shape for
a database and the wrong shape for a person checking 1,270 emails by eye.
Nobody reads 1,270 rows; they read twenty and assume the rest.

So this collapses. Templated copy repeats hard: the opening line varies per
row but the follow-ups are nearly identical, and the greeting is one word
from a short list. Every sheet after the first shows distinct values with a
count and an example address, so a wrong name or an odd business name shows up
as one line to look at instead of hiding in a thousand.

The riskiest fields come first, because attention runs out: greetings, then
the business name in the sentence, then the opening line, then the rest.

    python review_book.py              -> Pye-review.xlsx
"""
import collections
import csv
import os
import sys

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402
import render_copy as R                                      # noqa: E402

OUT = os.path.join(ROOT, 'Pye-review.xlsx')
if '-o' in sys.argv:
    OUT = sys.argv[sys.argv.index('-o') + 1]
# Excel takes an exclusive lock on an open file, so a rebuild while the last
# one is still on screen dies with PermissionError after doing all the work.
# Write beside it rather than lose the run.
if os.path.exists(OUT):
    try:
        open(OUT, 'a+b').close()
    except PermissionError:
        base, ext = os.path.splitext(OUT)
        OUT = base + '-new' + ext
        print('the old workbook is open in Excel, writing %s instead'
              % os.path.basename(OUT))
HEAD = PatternFill('solid', fgColor='1F2937')
HEADF = Font(color='FFFFFF', bold=True)
WARN = PatternFill('solid', fgColor='FEF3C7')


def body_of(row, n=1):
    """Touch n without the signature and legal footer, which are identical
    on every row and only get in the way of reading."""
    t = row.get('touch%d_body' % n) or ''
    return t.split('\n\nBest,')[0].strip()


def opening(row):
    """The first line that is not the greeting: the one sentence that is
    different for every lead, and therefore the one that can be wrong."""
    lines = [l for l in body_of(row).split('\n') if l.strip()]
    if not lines:
        return ''
    return lines[1].strip() if lines[0].startswith('Hi ') and len(lines) > 1 \
        else lines[0].strip()


def greeting(row):
    b = body_of(row)
    return b.split('\n')[0].strip() if b.startswith('Hi ') else '(no greeting)'


def sheet(wb, title, cols, rows, widths, wrap=()):
    ws = wb.create_sheet(title)
    ws.append(cols)
    for i, c in enumerate(cols, 1):
        cell = ws.cell(1, i)
        cell.fill, cell.font = HEAD, HEADF
        ws.column_dimensions[get_column_letter(i)].width = widths[i - 1]
    for r in rows:
        ws.append(r)
    for i, c in enumerate(cols, 1):
        if c in wrap:
            for cell in ws[get_column_letter(i)][1:]:
                cell.alignment = Alignment(wrap_text=True, vertical='top')
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    return ws


def main():
    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r)]
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    # ---- 1. how to read this -------------------------------------------
    ws = wb.create_sheet('READ ME')
    ws.column_dimensions['A'].width = 110
    for line in [
        'HOW TO CHECK THIS LIST',
        '',
        'Sheets are ordered by how likely they are to contain a mistake, not',
        'by how much data they hold. Work down from the top and stop when you',
        'are satisfied.',
        '',
        '1. GREETINGS     Every "Hi X," we will send, with a count and a real',
        '                 address. %d rows get a name, %d get no greeting at',
        '                 all. A wrong name is the single worst error here, so',
        '                 this sheet is first. Check the name suits the address.',
        '',
        '2. NAMES USED    Every business name exactly as it appears inside a',
        '                 sentence. Registry names read oddly in prose: look for',
        '                 branch suffixes, a repeated city, a stray trailing',
        '                 full stop, or anything you would not say out loud.',
        '',
        '3. OPENING LINES The one sentence that differs per lead. Everything',
        '                 after it is identical across the sequence.',
        '',
        '4. SUBJECTS      Every subject line we will send.',
        '',
        '5. FOLLOW-UPS    Touches 2, 3 and 4. These collapse to a handful of',
        '                 distinct bodies, so this sheet is short.',
        '',
        '6. EVERY EMAIL   All %d rows with the full touch 1 body, if you want',
        '                 to spot-check or filter.',
        '',
        'Counts are the number of leads that get that exact text.',
        '',
        'WHAT THIS CANNOT TELL YOU: whether a catch-all domain is a real',
        'mailbox (409 of these), whether a location count is truly 3+, or',
        'whether the product claims are accurate. Only a pilot send and Jegil',
        'can settle those.',
    ]:
        ws.append([line % (sum(1 for r in rows if greeting(r) != '(no greeting)'),
                           sum(1 for r in rows if greeting(r) == '(no greeting)'))
                   if '%d rows get a name' in line
                   else (line % len(rows) if '%d rows with the full' in line
                         else line)])
    ws['A1'].font = Font(bold=True, size=14)

    # ---- 2. greetings ---------------------------------------------------
    g = collections.defaultdict(list)
    for r in rows:
        g[greeting(r)].append(r)
    data = sorted(((k, len(v), v[0]['email'],
                    '; '.join(x['email'] for x in v[1:4]))
                   for k, v in g.items()), key=lambda x: -x[1])
    sheet(wb, 'GREETINGS',
          ['greeting', 'leads', 'first address', 'other addresses'],
          data, [26, 8, 38, 60], wrap=('other addresses',))

    # ---- 3. business names as used in the copy --------------------------
    n = collections.defaultdict(list)
    for r in rows:
        n[R.fill('{restaurant}', r)].append(r)
    data = sorted(((k, len(v), v[0].get('city') or '', v[0].get('state') or '',
                    v[0]['email']) for k, v in n.items()),
                  key=lambda x: x[0].lower())
    sheet(wb, 'NAMES USED',
          ['name used in the sentence', 'leads', 'city', 'state', 'example address'],
          data, [46, 8, 20, 8, 38])

    # ---- 4. opening lines ------------------------------------------------
    o = collections.defaultdict(list)
    for r in rows:
        o[(r['sequence'][:1], opening(r))].append(r)
    data = sorted(((k[0], k[1], len(v), v[0]['email']) for k, v in o.items()),
                  key=lambda x: (x[0], -x[2]))
    sheet(wb, 'OPENING LINES',
          ['seq', 'opening line', 'leads', 'example address'],
          data, [6, 86, 8, 38], wrap=('opening line',))

    # ---- 5. subjects ------------------------------------------------------
    s = collections.Counter((r['sequence'][:1], r['touch1_subject']) for r in rows)
    data = sorted(((k[0], k[1], c) for k, c in s.items()),
                  key=lambda x: (x[0], -x[2]))
    sheet(wb, 'SUBJECTS', ['seq', 'subject', 'leads'], data, [6, 64, 8])

    # ---- 6. follow-ups ----------------------------------------------------
    f = collections.Counter()
    for r in rows:
        for t in (2, 3, 4):
            f[(r['sequence'][:1], t, body_of(r, t))] += 1
    data = sorted(((k[0], k[1], k[2], c) for k, c in f.items()),
                  key=lambda x: (x[0], x[1], -x[3]))
    sheet(wb, 'FOLLOW-UPS', ['seq', 'touch', 'body', 'leads'],
          data, [6, 100, 8, 8], wrap=('body',))

    # ---- 7. everything ----------------------------------------------------
    cols = ['email', 'greeting', 'name used', 'city', 'state', 'sequence',
            'POS', 'proof line', 'subject', 'touch 1']
    data = [[r['email'], greeting(r), R.fill('{restaurant}', r),
             r.get('city') or '', r.get('state') or '', r['sequence'],
             r.get('pos_vendor') or '',
             'Dunkin' if R.PROOF_DUNKIN in (r.get('touch1_body') or '')
             else '30 Burgers',
             r['touch1_subject'], body_of(r)] for r in rows]
    data.sort(key=lambda x: (x[5], x[1] == '(no greeting)', x[0]))
    sheet(wb, 'EVERY EMAIL', cols, data,
          [38, 20, 32, 18, 7, 30, 16, 12, 40, 90], wrap=('touch 1',))

    wb.save(OUT)
    print('%s' % OUT)
    print('%d leads' % len(rows))
    print('  %d distinct greetings' % len(g))
    print('  %d distinct business names' % len(n))
    print('  %d distinct opening lines' % len(o))
    print('  %d distinct subjects' % len(s))
    print('  %d distinct follow-up bodies' % len(f))


if __name__ == '__main__':
    main()
