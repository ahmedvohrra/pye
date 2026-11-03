"""Count an operator's locations from their OWN site, and keep the addresses.

Sequence H tells 439 people "you run several locations". The number behind that
comes from counting venues in OpenStreetMap, which is fine as far as it goes but
is somebody else's data. On 2026-09-30 Jegil said plainly that he did not trust
the extraction, and a 6-row spot check could only confirm 2 of the location
claims by hand. "Not contradicted" is not the same as "proven", and H is the
largest segment we send.

So this re-counts from the source the reader would check themselves: the
restaurant's own website. Four methods, best first, and the one that answered is
recorded alongside the count:

  sitemap     /locations/<slug> URLs in sitemap.xml. The cleanest signal there
              is: a page per store, published by them, no parsing of prose.
  jsonld      schema.org Restaurant/LocalBusiness blocks with a postalAddress.
              Machine-readable and written by the site itself.
  zip         distinct "ST 12345" on a locations page.
  address     distinct street addresses on a locations page.

A site that answers with nothing is left alone rather than marked wrong. The
OSM count stands on those rows and says so; this only ever adds evidence.

Resumable: every site read is appended to data/locations/site_units_verified.csv,
including the ones that found nothing, so a killed run costs one site.

  python verify_units.py                 every send-ready H row
  python verify_units.py --limit 20      a slice, to sanity-check first
"""
import argparse
import collections
import csv
import os
import re
import sys
import json
import concurrent.futures as cf
from urllib.parse import urlparse, urljoin

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402
from sendable import sendable                                # noqa: E402

OUT = os.path.join(ROOT, 'data', 'locations', 'site_units_verified.csv')
COLS = ['website', 'claimed', 'found', 'method', 'evidence', 'outcome']

PATHS = ['/locations', '/location', '/our-locations', '/find-us', '/visit',
         '/stores', '/restaurants', '/contact', '/locations/']

ZIP = re.compile(r'\b([A-Z]{2})\s+(\d{5})(?:-\d{4})?\b')
STREET = re.compile(
    r'\b(\d{1,6})\s+((?:[A-Z][A-Za-z.\'-]+\s+){1,4})'
    r'(St|Street|Ave|Avenue|Blvd|Boulevard|Rd|Road|Dr|Drive|Way|Ln|Lane|'
    r'Pl|Place|Hwy|Highway|Pkwy|Parkway|Ct|Court|Ter|Terrace|Cir|Circle)\b')
# a locations index links one page per store; these are the slugs it uses
LOC_URL = re.compile(r'/(?:locations?|stores?|restaurants?)/([a-z0-9][a-z0-9\-]{2,60})/?(?:["\'<]|$)', re.I)
# words that look like a store slug but are the index page or a filter
NOT_A_STORE = {'all', 'index', 'list', 'map', 'search', 'near-me', 'nearby',
               'coming-soon', 'new', 'locations', 'stores', 'restaurants'}


def host(u):
    if not u:
        return ''
    try:
        h = urlparse(u if '://' in u else 'http://' + u).netloc.lower()
    except ValueError:
        return ''
    return h[4:] if h.startswith('www.') else h


def from_sitemap(base):
    """Store pages listed in the site's own sitemap. The strongest evidence."""
    slugs = set()
    for sm in ('/sitemap.xml', '/sitemap_index.xml', '/sitemap-index.xml'):
        xml = P.fetch(base + sm, timeout=10, deadline=22)
        if not xml:
            continue
        # a sitemap index points at more sitemaps; follow the ones that look
        # like they hold store pages
        for child in re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', xml)[:40]:
            if child.endswith('.xml') and re.search(r'(location|store|restaurant)', child, re.I):
                sub = P.fetch(child, timeout=10, deadline=22)
                if sub:
                    xml += sub
        for m in LOC_URL.finditer(xml):
            s = m.group(1).lower()
            if s not in NOT_A_STORE and not s.isdigit():
                slugs.add(s)
        if slugs:
            return slugs
    return slugs


def from_jsonld(html):
    """schema.org blocks with a postal address, written by the site itself."""
    out = set()
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>',
                            html, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except Exception:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack += node
            elif isinstance(node, dict):
                stack += [v for v in node.values()
                          if isinstance(v, (dict, list))]
                addr = node.get('address')
                if isinstance(addr, dict):
                    bits = [addr.get('streetAddress'), addr.get('addressLocality'),
                            addr.get('postalCode')]
                    key = ' '.join(str(b) for b in bits if b).strip()
                    if len(key) > 8:
                        out.add(key)
    return out


def read(site, claimed):
    base = site.rstrip('/')
    home = P.fetch(site, timeout=12, deadline=28)
    if not home:
        return {'website': site, 'claimed': claimed, 'outcome': 'unreachable'}

    slugs = from_sitemap(base)
    if len(slugs) >= 2:
        return {'website': site, 'claimed': claimed, 'found': len(slugs),
                'method': 'sitemap', 'outcome': 'counted',
                'evidence': ' | '.join(sorted(slugs)[:12])[:300]}

    pages = [home]
    for p in PATHS:
        h = P.fetch(base + p, timeout=9, deadline=20)
        if h:
            pages.append(h)
            if len(pages) >= 4:
                break

    best = {}
    for html in pages:
        j = from_jsonld(html)
        if len(j) > len(best.get('jsonld', ())):
            best['jsonld'] = j
        txt = re.sub(r'<[^>]+>', ' ', html)
        z = {'%s %s' % (m.group(1), m.group(2)) for m in ZIP.finditer(txt)}
        if len(z) > len(best.get('zip', ())):
            best['zip'] = z
        a = {' '.join(m.group(0).split()) for m in STREET.finditer(txt)}
        if len(a) > len(best.get('address', ())):
            best['address'] = a

    for method in ('jsonld', 'zip', 'address'):
        got = best.get(method) or set()
        if len(got) >= 2:
            return {'website': site, 'claimed': claimed, 'found': len(got),
                    'method': method, 'outcome': 'counted',
                    'evidence': ' | '.join(sorted(got)[:12])[:300]}

    return {'website': site, 'claimed': claimed, 'outcome': 'reachable, nothing countable'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=16)
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r) and r['sequence'].startswith('H') and r['website']]

    done = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT, encoding='utf-8-sig')):
            done.add(host(r.get('website')))

    todo, seen = [], set()
    for r in rows:
        h = host(r['website'])
        if h and h not in done and h not in seen:
            seen.add(h)
            todo.append((r['website'], r.get('units_seen') or ''))
    if a.limit:
        todo = todo[:a.limit]

    print('%d H rows, %d distinct sites to read (%d already done)'
          % (len(rows), len(todo), len(done)), flush=True)
    if not todo:
        return

    new = not os.path.exists(OUT)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
    if new:
        w.writeheader()

    tally, agree, n = collections.Counter(), collections.Counter(), 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(read, s, c): s for s, c in todo}
        for f in cf.as_completed(futs):
            try:
                row = f.result()
            except Exception as e:
                row = {'website': futs[f], 'outcome': 'error: %s' % type(e).__name__}
            w.writerow(row)
            fh.flush()
            n += 1
            tally[row['outcome']] += 1
            if row.get('found'):
                try:
                    c = int(row['claimed'] or 0)
                except ValueError:
                    c = 0
                agree['site confirms 3+' if row['found'] >= 3 else
                      'site shows under 3'] += 1
                agree['site >= our count' if row['found'] >= c else
                      'site < our count'] += 1
            if n % 40 == 0:
                print('  %d/%d  %s' % (n, len(todo), dict(tally)), flush=True)
    fh.close()

    print('\n%d sites read' % n)
    for k, c in tally.most_common():
        print('  %-32s %4d  %5.1f%%' % (k, c, 100.0 * c / max(n, 1)))
    print('\nof the ones we could count:')
    for k, c in agree.most_common():
        print('  %-26s %4d' % (k, c))


if __name__ == '__main__':
    main()
