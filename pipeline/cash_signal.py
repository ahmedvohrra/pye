"""Flag restaurants whose own website says they take a lot of cash (Jègil, 2026-12-08).

Free: fetches each site's homepage plus up to 3 linked menu/about/FAQ/order
pages with plain HTTP. No paid API. Stores the matched words as evidence so
every flag can be checked by hand.

  python pipeline/cash_signal.py                 # master + storefront sites
  python pipeline/cash_signal.py --limit 50      # quick test

Writes build/cash_signal.csv: website, restaurant, email, source_file,
cash_level (strong/weak), phrase, snippet, page.
"""
import argparse
import concurrent.futures as cf
import csv
import os
import re
import sys
from urllib.parse import urljoin, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from restaurant_email import fetch   # noqa: E402

OUT = os.path.join(ROOT, 'build', 'cash_signal.csv')
SOURCES = [('master_with_copy.csv', 'website', 'restaurant', 'email')] + [
    ('build/storefronts_emails_run%s.csv' % n, 'website', 'name', 'rest_email') for n in ('1', '2', '4')]

# strong = the business says cash is required or rewarded; weak = cash is merely mentioned
STRONG = [r'cash[\s-]+only', r'cash[\s-]+preferred', r'cash\s+discount', r'discount\s+for\s+(?:paying\s+)?cash',
          r'cash\s+price', r'cash\s+and\s+card\s+pric', r'dual\s+pricing', r'non[\s-]?cash\s+adjustment',
          r'atm\s+(?:on[\s-]+site|inside|on\s+premises|available)', r'(?:credit\s+)?card\s+surcharge',
          r'no\s+(?:credit\s+)?cards?\s+accepted', r'we\s+do\s+not\s+accept\s+(?:credit\s+)?cards']
WEAK = [r'pay\s+(?:with\s+)?cash\s+at\s+pick[\s-]?up', r'cash\s+at\s+pick[\s-]?up', r'pay\s+in\s+cash',
        r'cash\s+on\s+delivery']
NEG = re.compile(r'(?:not|no\s+longer|never)\s+(?:a\s+)?cash[\s-]+only|cashless|no\s+cash', re.I)
LINK = re.compile(r'href=["\']([^"\'#]+)["\']', re.I)
WANT = re.compile(r'menu|about|faq|order|location|info|policy', re.I)
TAG = re.compile(r'<script.*?</script>|<style.*?</style>|<[^>]+>', re.S | re.I)


def text_of(html):
    return re.sub(r'\s+', ' ', TAG.sub(' ', html or ''))


def scan(site):
    html = fetch(site)
    if not html:
        return None
    pages = [(site, html)]
    host = urlparse(site).netloc
    links = []
    for h in LINK.findall(html):
        u = urljoin(site, h)
        if urlparse(u).netloc == host and WANT.search(u) and u not in links and u.rstrip('/') != site.rstrip('/'):
            links.append(u)
    for u in links[:3]:
        pages.append((u, fetch(u) or ''))
    best = None
    for url, h in pages:
        t = text_of(h)
        for level, pats in (('strong', STRONG), ('weak', WEAK)):
            for p in pats:
                m = re.search(p, t, re.I)
                if not m:
                    continue
                snip = t[max(0, m.start() - 60):m.end() + 60].strip()
                if NEG.search(snip):
                    continue
                if not best or (level == 'strong' and best[0] == 'weak'):
                    best = (level, m.group(0), snip, url)
                break
        if best and best[0] == 'strong':
            break
    return best or ('', '', '', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--missing', action='store_true',
                    help='scan only sites not in build/cash_signal.csv yet and add them (after a network drop)')
    a = ap.parse_args()
    prev = list(csv.DictReader(open(OUT, encoding='utf-8'))) if a.missing and os.path.exists(OUT) else []
    have = {r['website'].lower().rstrip('/') for r in prev}
    sites = {}
    for f, sc, nc, ec in SOURCES:
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p, encoding='utf-8-sig')):
            s = (r.get(sc) or '').strip()
            if not s.startswith('http'):
                continue
            k = s.lower().rstrip('/')
            sites.setdefault(k, {'website': s, 'restaurant': r.get(nc, ''), 'email': r.get(ec, ''),
                                 'source_file': f})
    todo = [v for k, v in sites.items() if k not in have][:a.limit or None]
    print('%d sites to scan' % len(todo), flush=True)
    out, done = list(prev), 0
    with cf.ThreadPoolExecutor(24) as ex:
        for row, res in zip(todo, ex.map(lambda r: scan(r['website']), todo)):
            done += 1
            if done % 500 == 0:
                print(done, 'scanned', flush=True)
            if res is None:
                continue
            row = dict(row, cash_level=res[0], phrase=res[1], snippet=res[2][:200], page=res[3])
            out.append(row)
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    import collections
    print('%d reachable of %d new, %d in file -> %s' % (len(out) - len(prev), len(todo), len(out), OUT))
    print(collections.Counter(r['cash_level'] or 'none' for r in out))
    print(collections.Counter(r['phrase'].lower() for r in out if r['cash_level']).most_common(15))


if __name__ == '__main__':
    main()
