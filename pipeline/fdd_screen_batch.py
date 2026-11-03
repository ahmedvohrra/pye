"""Screen the rest of the FDD universe for usable franchisee contacts.

99 of 372 food brands were screened earlier; 21 of those (21%) held emails or
names in their Item 20 exhibits, and Dunkin' alone produced the 116 franchisee
rows we send today. This works through the remaining brands.

For each brand: download the FDD from the state registry, run screener.py over
it, record the counts, delete the PDF (they are 10-80MB each).

Resumable, and appends to data/fdd/fdd_brand_screen.csv as it goes, so an
interrupted run keeps everything it had finished. A brand that fails to
download is recorded with a reason rather than retried forever.

  python fdd_screen_batch.py [--limit N]
"""
import csv, os, sys, time, traceback
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screener

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
UNIVERSE = os.path.join(ROOT, 'data', 'fdd', 'fdd_food_brand_universe.csv')
SCREEN = os.path.join(ROOT, 'data', 'fdd', 'fdd_brand_screen.csv')
TMP = os.path.join(ROOT, 'build', '_fdd_tmp.pdf')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Safari/537.36')


def verdict(emails, people):
    """Same grading the first 99 used."""
    if emails >= 20:
        return 'A mail directly'
    if emails >= 3:
        return 'B some emails'
    if people >= 40:
        return 'C names, enrich'
    if people >= 10:
        return 'D names, enrich'
    return 'E skip'


def main():
    limit = 0
    if '--limit' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--limit') + 1])

    universe = list(csv.DictReader(open(UNIVERSE, encoding='utf-8-sig')))
    done_rows = list(csv.DictReader(open(SCREEN, encoding='utf-8-sig')))
    fields = list(done_rows[0].keys()) if done_rows else [
        'brand', 'franchisor', 'fdd_year', 'pages', 'exhibit_pages',
        'unique_emails', 'unique_people', 'verdict']
    done = {r['brand'].strip().lower() for r in done_rows}
    todo = [r for r in universe if r.get('brand', '').strip().lower() not in done]
    if limit:
        todo = todo[:limit]
    print('%d screened already, %d to go' % (len(done), len(todo)), flush=True)

    fh = open(SCREEN, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=fields, extrasaction='ignore')
    kept = 0
    for i, b in enumerate(todo, 1):
        brand, url = b.get('brand', ''), b.get('pdf_url', '')
        row = {'brand': brand, 'franchisor': b.get('franchisor', ''),
               'fdd_year': b.get('year', ''), 'pages': '', 'exhibit_pages': '',
               'unique_emails': 0, 'unique_people': 0, 'verdict': 'E skip'}
        try:
            r = requests.get(url, headers={'User-Agent': UA}, timeout=180, stream=True)
            r.raise_for_status()
            with open(TMP, 'wb') as out:
                for chunk in r.iter_content(1 << 20):
                    out.write(chunk)
            res = screener.screen_pdf(TMP)
            row.update({'pages': res['pages'], 'exhibit_pages': res['exhibit_pages'],
                        'unique_emails': res['unique_emails'],
                        'unique_people': res['unique_people'],
                        'verdict': verdict(res['unique_emails'], res['unique_people'])})
            if not row['verdict'].startswith('E'):
                kept += 1
            print('%3d/%d %-34s emails=%-4s people=%-4s %s'
                  % (i, len(todo), brand[:34], row['unique_emails'],
                     row['unique_people'], row['verdict']), flush=True)
        except Exception as e:
            row['verdict'] = 'F failed: %s' % str(e)[:60]
            print('%3d/%d %-34s FAILED %s' % (i, len(todo), brand[:34], str(e)[:70]), flush=True)
        w.writerow(row)
        fh.flush()
        try:
            os.remove(TMP)
        except OSError:
            pass
        time.sleep(1)
    fh.close()
    print('\ndone. %d of %d brands worth extracting' % (kept, len(todo)), flush=True)
    os._exit(0)


if __name__ == '__main__':
    main()
