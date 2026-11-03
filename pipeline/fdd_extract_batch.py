"""Run fdd_extract over every brand the screener said was worth extracting.

fdd_screen_batch.py graded all 368 food brands by what their Item 20 exhibits
hold. 70 of them scored A or B, meaning the PDF carries real franchisee email
addresses; Dunkin' alone holds 252. This pulls those rows out for all of them.

It reuses the pdf_url the screener already downloaded from, rather than
re-searching the registry, so the extraction lines up with the grade.

Resumable. Every brand's rows are appended as soon as that brand finishes and
the brand is recorded in a done-list, so an interrupted run keeps its work.
PDFs are deleted after each brand (they run 10-80MB).

  python fdd_extract_batch.py                  # A and B brands
  python fdd_extract_batch.py --grades ABCD    # include name-only brands
  python fdd_extract_batch.py --limit 5
"""
import csv, os, sys, time
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fdd_extract

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
UNIVERSE = os.path.join(ROOT, 'data', 'fdd', 'fdd_food_brand_universe.csv')
SCREEN = os.path.join(ROOT, 'data', 'fdd', 'fdd_brand_screen.csv')
OUT = os.path.join(ROOT, 'data', 'fdd', 'fdd_item20_all.csv')
LOG = os.path.join(ROOT, 'data', 'fdd', 'fdd_extract_done.csv')
TMP = os.path.join(ROOT, 'build', '_fdd_extract_tmp.pdf')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Safari/537.36')
COLS = ['brand', 'verdict', 'kind', 'page', 'state', 'email', 'phone', 'line']


def main():
    grades = 'AB'
    limit = 0
    if '--grades' in sys.argv:
        grades = sys.argv[sys.argv.index('--grades') + 1].upper()
    if '--limit' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--limit') + 1])

    urls = {r['brand'].strip().lower(): r.get('pdf_url', '')
            for r in csv.DictReader(open(UNIVERSE, encoding='utf-8-sig'))}
    screen = list(csv.DictReader(open(SCREEN, encoding='utf-8-sig')))

    done = set()
    if os.path.exists(LOG):
        done = {r['brand'].strip().lower()
                for r in csv.DictReader(open(LOG, encoding='utf-8-sig'))}

    todo = [r for r in screen
            if r['verdict'][:1] in grades
            and r['brand'].strip().lower() not in done
            and urls.get(r['brand'].strip().lower())]
    todo.sort(key=lambda r: -int(r['unique_emails'] or 0))
    if limit:
        todo = todo[:limit]
    print('grades %s: %d done already, %d to go' % (grades, len(done), len(todo)), flush=True)

    new_out = not os.path.exists(OUT)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
    if new_out:
        w.writeheader()
    new_log = not os.path.exists(LOG)
    lg = open(LOG, 'a', newline='', encoding='utf-8')
    lw = csv.DictWriter(lg, fieldnames=['brand', 'verdict', 'rows', 'emails', 'note'])
    if new_log:
        lw.writeheader()

    total_mail = 0
    for i, b in enumerate(todo, 1):
        brand = b['brand'].strip()
        note, rows = '', []
        try:
            r = requests.get(urls[brand.lower()], headers={'User-Agent': UA},
                             timeout=300, stream=True)
            r.raise_for_status()
            with open(TMP, 'wb') as out:
                for chunk in r.iter_content(1 << 20):
                    out.write(chunk)
            rows = fdd_extract.extract(TMP)
            for row in rows:
                row['brand'] = brand
                row['verdict'] = b['verdict']
            w.writerows(rows)
            fh.flush()
        except Exception as e:
            note = str(e)[:80]
        mails = len({x['email'] for x in rows if x.get('email')})
        total_mail += mails
        # Only a brand that actually got through is recorded as done. Cold Stone
        # died on a connection reset on 2026-09-24, was written to the done-list
        # anyway, and would never have been retried: a network blip would have
        # quietly cost us a brand. A failure is left off the list so the next
        # run picks it up.
        if not note:
            lw.writerow({'brand': brand, 'verdict': b['verdict'], 'rows': len(rows),
                         'emails': mails, 'note': note})
            lg.flush()
        print('%3d/%d %-34s rows=%-5d emails=%-4d %s'
              % (i, len(todo), brand[:34], len(rows), mails, note), flush=True)
        try:
            os.remove(TMP)
        except OSError:
            pass
        time.sleep(1)

    fh.close()
    lg.close()
    print('\ndone. %d unique emails across %d brands -> %s'
          % (total_mail, len(todo), OUT), flush=True)
    os._exit(0)


if __name__ == '__main__':
    main()
