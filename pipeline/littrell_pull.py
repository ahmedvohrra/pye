"""Decode the Littrell sheets downloaded through the Google Drive connector.

The Drive connector returns an .xlsx export as base64 inside a JSON file. This
writes the real workbook to data/littrell/raw/ and lists every tab, so batch 2
(1,455 reviewed contacts) and the Brizo sheet (517 reviewed) can be read in full.
Chrome was not connected on 2026-09-16, so this replaced the browser step.

  python littrell_pull.py <downloaded-json> <out-name.xlsx> [...]
"""
import base64, json, os, sys
import openpyxl

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'data', 'littrell', 'raw')
os.makedirs(OUT, exist_ok=True)

args = sys.argv[1:]
for src, name in zip(args[0::2], args[1::2]):
    j = json.load(open(src, encoding='utf-8'))
    path = os.path.join(OUT, name)
    open(path, 'wb').write(base64.b64decode(j['content']))
    wb = openpyxl.load_workbook(path, read_only=True)
    print('\n== %s -> %s' % (j.get('title'), path))
    for ws in wb.worksheets:
        first = next(ws.iter_rows(max_row=1, values_only=True), ())
        print('  tab %-30r rows=%-6s header=%s' % (ws.title, ws.max_row, [c for c in first if c][:10]))
