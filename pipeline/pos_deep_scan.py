"""Deeper POS / ordering scan for chains (2026-12-02).

pos_detect.py reads only the homepage, which big chains often block or render
in JavaScript. This follows the money instead:

  1. homepage links whose text or URL says order / menu / pickup / delivery
  2. common ordering subdomains (order., ordering., online., orderonline.)
  3. DNS CNAME of those subdomains (free, via dns.google): a CNAME to an
     ordering vendor's host names the vendor even when the page is blocked

and matches the extra enterprise vendors big chains use (PAR Brink, Xenial,
NCR Aloha, Qu, Oracle Micros, Tillster, Lunchbox, Thanx, Punchh...).

Every hit keeps where it was seen (page URL or CNAME) as evidence. An ordering
vendor is not always the POS: Olo, Tillster, Lunchbox, Thanx sit on top of a POS.

  python pipeline/pos_deep_scan.py build/pos_check_sites.csv -o build/pos_deep.csv
"""
import argparse
import concurrent.futures as cf
import csv
import re
import sys
from urllib.parse import urljoin, urlparse

import requests

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from pos_detect import fetch, POS  # noqa: E402

EXTRA = [
    ('PAR Brink', r'brinkpos\.net|brinkpos\.com|partech\.com|par\.?brink', 'high'),
    ('Xenial', r'xenial\.com|xenialinc', 'high'),
    ('NCR Aloha', r'ncrvoyix|ncr\.com|ncrsilver|aloha-?online|alohaorderonline|ncrsavor|myaloha', 'high'),
    ('Qu POS', r'qubeyond\.com|qu\.pos|\bqupos\b', 'high'),
    ('Oracle Micros', r'micros\.com|simphony|oraclecloud\.com/.*food', 'high'),
    ('HungerRush', r'hungerrush\.com|hungerrush', 'high'),
    ('Tillster', r'tillster\.com|tillster', 'low'),
    ('Lunchbox', r'lunchbox\.io|lunchbox\.page', 'low'),
    ('Thanx', r'thanx\.com', 'low'),
    ('Punchh (PAR)', r'punchh\.com', 'low'),
    ('Bite', r'getbite\.com|bite\.ai', 'low'),
    ('Splickit', r'splickit', 'low'),
    ('Givex', r'givex\.com', 'low'),
    ('Paytronix', r'paytronix|myguestaccount\.com', 'low'),
    ('Craver', r'craverapp\.com|cravertech', 'low'),
    ('Rally (Olo)', r'olo\.com|olocdn|olosvc', 'low'),
]
ALL = [(n, re.compile(p, re.I), c) for n, p, c in EXTRA + POS if n not in ('DoorDash', 'UberEats', 'Grubhub', 'Wix ordering')]
ORDERY = re.compile(r'order|menu|pickup|pick-up|delivery|catering|locations?', re.I)
SUBS = ['order', 'ordering', 'online', 'orderonline', 'orders']


def cname(host):
    try:
        j = requests.get('https://dns.google/resolve', params={'name': host, 'type': 'CNAME'}, timeout=10).json()
        return ' '.join(a.get('data', '') for a in j.get('Answer', []))
    except Exception:
        return ''


def match(text, where):
    out = []
    for n, rx, c in ALL:
        m = rx.search(text or '')
        if m:
            out.append((n, c, where, m.group(0)))
    return out


def scan(domain):
    hits, pages = [], []
    home = 'https://' + domain
    html = fetch(home)
    pages.append((home, html))
    if html:
        for href, txt in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', html, re.I | re.S)[:400]:
            if ORDERY.search(href) or ORDERY.search(re.sub('<[^>]+>', '', txt)):
                u = urljoin(home, href)
                if u.startswith('http') and u not in [p[0] for p in pages]:
                    pages.append((u, None))
            if len(pages) > 6:
                break
    for s in SUBS:
        h = '%s.%s' % (s, domain)
        cn = cname(h)
        if cn:
            hits += match(cn, 'CNAME %s -> %s' % (h, cn))
            pages.append(('https://' + h, None))
    for i, (u, body) in enumerate(pages):
        if body is None:
            body = fetch(u)
        hits += match(body, u)
        final = urlparse(u).netloc
        hits += match(final, u)
    best = {}
    for n, c, where, ev in hits:
        best.setdefault(n, (c, where, ev))
    high = [n for n, v in best.items() if v[0] == 'high']
    low = [n for n, v in best.items() if v[0] == 'low']
    ev = '; '.join('%s: %s (%s)' % (n, best[n][2], best[n][1][:80]) for n in high + low)
    return {'domain': domain, 'pos_seen': '|'.join(high), 'ordering_seen': '|'.join(low),
            'pages_read': sum(1 for _, b in pages if b is not None) , 'home_ok': bool(html), 'evidence': ev[:600]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv')
    ap.add_argument('-o', '--out', required=True)
    a = ap.parse_args()
    doms = [r['website'].replace('https://', '').strip('/') for r in csv.DictReader(open(a.csv, encoding='utf-8'))]
    with cf.ThreadPoolExecutor(12) as ex:
        res = list(ex.map(scan, doms))
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(res[0]))
        w.writeheader()
        w.writerows(res)
    print('%d sites, home blocked/empty %d, POS seen %d, ordering seen %d -> %s' % (
        len(res), sum(not r['home_ok'] for r in res), sum(bool(r['pos_seen']) for r in res),
        sum(bool(r['ordering_seen']) for r in res), a.out))


if __name__ == '__main__':
    main()
