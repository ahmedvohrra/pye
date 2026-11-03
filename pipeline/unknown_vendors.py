"""What ordering platforms are we failing to recognise?

2,398 rows have a website and no trigger. Some of those sites do link out to an
ordering platform, just not one pos_detect knows. This samples them, reads the
outbound links on the homepage, and reports the hosts that look like ordering or
POS services and are not in our pattern list.

Output is a ranked list of candidate vendors, with an example site for each, so
a pattern is only added after seeing the real link. Nothing is added
automatically: the Olo/Wix mistake came from a pattern written without looking
at what it matched.

  python unknown_vendors.py [--sample 150] [--workers 16]
"""
import argparse, collections, csv, os, re, sys
import concurrent.futures as cf
from urllib.parse import urlparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pos_detect as P

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'data', 'locations', 'unknown_vendors.csv')

# hosts we already understand, or that tell us nothing
KNOWN = re.compile(
    r'(toasttab|square\.site|squareup|clover|spoton|skytab|shift4|harbortouch|'
    r'positouch|restaurantmanager|futurepos|heartland|doordash|ubereats|grubhub|'
    r'slicelife|chownow|olo\.com|bentobox|popmenu|menufy|seamless|postmates|'
    r'google|facebook|instagram|twitter|x\.com|tiktok|youtube|linkedin|yelp|'
    r'tripadvisor|opentable|resy|mailchimp|wixstatic|wix\.com|squarespace|'
    r'godaddy|cloudflare|gstatic|fontawesome|jquery|bootstrap|w3\.org|'
    r'schema\.org|apple\.com|paypal|stripe|shopify|wordpress|gravatar|'
    r'ytimg|doubleclick|googletagmanager|adobe|typekit|maps\.)', re.I)

# a link worth reporting looks like ordering, not like a blog
ORDERISH = re.compile(r'order|menu|food|eat|delivery|pickup|kiosk|pos|dine|table|'
                      r'reserve|checkout|cart|store', re.I)


def links(html, own_host):
    out = set()
    for m in re.finditer(r'https?://([a-z0-9.-]+)([^"\'<> ]*)', html or '', re.I):
        host, path = m.group(1).lower(), m.group(2)
        if host.startswith('www.'):
            host = host[4:]
        if host == own_host or host.endswith('.' + own_host) or own_host.endswith('.' + host):
            continue
        if KNOWN.search(host):
            continue
        if ORDERISH.search(host) or ORDERISH.search(path):
            out.add((host, (m.group(0))[:110]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sample', type=int, default=150)
    ap.add_argument('--workers', type=int, default=16)
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
            if r.get('website') and not r.get('pos_vendor') and not r.get('sequence')]
    seen, sites = set(), []
    for r in rows:
        h = urlparse(r['website'] if '//' in r['website'] else '//' + r['website']).netloc.lower()
        if h and h not in seen:
            seen.add(h)
            sites.append(r['website'])
    sites = sites[:a.sample]
    print('%d sites sampled from %d no-trigger rows' % (len(sites), len(rows)), flush=True)

    hosts = collections.Counter()
    example, loaded, done = {}, 0, 0
    ex = cf.ThreadPoolExecutor(a.workers)
    futs = {ex.submit(P.fetch, s, 8, 22): s for s in sites}
    try:
        for f in cf.as_completed(futs, timeout=1200):
            done += 1
            s = futs[f]
            try:
                html = f.result()
            except Exception:
                html = ''
            if not html:
                continue
            loaded += 1
            own = urlparse(s if '//' in s else '//' + s).netloc.lower().replace('www.', '')
            for host, snippet in links(html, own):
                hosts[host] += 1
                example.setdefault(host, (s, snippet))
    except cf.TimeoutError:
        print('stopped at the time limit', flush=True)
    ex.shutdown(wait=False, cancel_futures=True)

    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['host', 'sites', 'example_site', 'example_link'])
        for host, n in hosts.most_common():
            if n >= 2:
                w.writerow([host, n, example[host][0], example[host][1]])
    print('%d of %d sites loaded' % (loaded, done))
    print('candidate platforms seen on 2+ sites:')
    for host, n in hosts.most_common(25):
        if n >= 2:
            print('  %-34s %3d   e.g. %s' % (host, n, example[host][1][:70]))
    print('-> %s' % OUT)
    os._exit(0)


if __name__ == '__main__':
    main()
