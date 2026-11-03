"""Take the human-typed columns out of the workbook before it is overwritten.

Pye-master.xlsx is generated, so a rebuild destroys it. Three columns in it are
not generated -- note_status, note_owner and note -- and this is what rescues
them into data/notes.csv, where build_master can merge them back on.

It reads every sheet that has an `email` header, so a note typed on HELD BACK
or ALL CONTACTS is picked up just the same as one typed on SEND READY.

Safety: a note already in notes.csv is never erased by a workbook that does not
mention that address. Only a cell that was deliberately blanked in a sheet that
*does* carry the row will clear it. Otherwise regenerating the workbook with a
shorter SEND READY tab would quietly delete history.

Also accepts a CSV export, so notes typed in Google Sheets can be pulled back
down as .csv without needing the .xlsx round trip:

  python read_notes.py ../Pye-master.xlsx
  python read_notes.py ~/Downloads/Pye-master-SEND-READY.csv
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notes as N


def from_xlsx(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        # the header is not always row 1: the row sheets carry a note line
        # above it, so find the row that actually has 'email' in it.
        head, hrow = None, 0
        for i, row in enumerate(ws.iter_rows(min_row=1, max_row=6,
                                             values_only=True), 1):
            vals = [str(c).strip() if c is not None else '' for c in row]
            if 'email' in vals:
                head, hrow = vals, i
                break
        if not head or not any(f in head for f in N.FIELDS):
            continue
        idx = {h: j for j, h in enumerate(head)}
        for row in ws.iter_rows(min_row=hrow + 1, values_only=True):
            yield head, idx, row
    wb.close()


def from_csv(path):
    rows = list(csv.reader(open(path, encoding='utf-8-sig')))
    for i, r in enumerate(rows[:6]):
        if 'email' in r:
            head = r
            idx = {h: j for j, h in enumerate(head)}
            for row in rows[i + 1:]:
                yield head, idx, row
            return
    sys.exit('%s has no email column' % path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile', nargs='?',
                    default=os.path.join(N.ROOT, 'Pye-master.xlsx'))
    ap.add_argument('-n', '--dry-run', action='store_true')
    a = ap.parse_args()

    if not os.path.exists(a.infile):
        print('no workbook at %s, nothing to harvest' % a.infile)
        return

    kept = N.load()
    before = len(kept)
    reader = from_csv if a.infile.lower().endswith('.csv') else from_xlsx

    # Gather across every sheet FIRST, then decide. The same address appears on
    # SEND READY, ALL CONTACTS and MY NOTES, and a note typed on one of them is
    # only on that one until the next rebuild writes it to all three. Deciding
    # sheet by sheet meant the last tab read -- with its blank cells -- wiped
    # what the first tab had just found.
    found, seen = {}, set()
    for head, idx, row in reader(a.infile):
        def cell(name):
            j = idx.get(name)
            if j is None or j >= len(row) or row[j] is None:
                return ''
            return str(row[j]).strip()

        e = cell('email').lower()
        if not e:
            continue
        seen.add(e)
        here = found.setdefault(e, {f: '' for f in N.FIELDS})
        for f in N.FIELDS:
            if f in idx and cell(f):
                here[f] = cell(f)

    touched = 0
    for e in seen:
        cur = kept.get(e, {f: '' for f in N.FIELDS})
        new = found[e]
        if any(new.values()):
            if new != cur:
                touched += 1
            kept[e] = new
        elif e in kept:
            # blank on every sheet that carries this row, and it used to have
            # something. That is a deliberate delete, not a missing column.
            touched += 1
            del kept[e]

    if a.dry_run:
        print('would keep %d notes (%d before), %d changed, %d addresses read'
              % (len(kept), before, touched, len(seen)))
        return

    n = N.save(kept)
    print('%d addresses read, %d notes kept (%d changed) -> %s'
          % (len(seen), n, touched, os.path.relpath(N.PATH, N.ROOT)))
    bad = [e for e, v in kept.items() if v.get('note_status') == N.BLOCKING_STATUS]
    if bad:
        print('%d marked "%s" and will be blocked on the next rebuild'
              % (len(bad), N.BLOCKING_STATUS))


if __name__ == '__main__':
    main()
