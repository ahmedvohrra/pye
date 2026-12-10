"""Find emails for SpotOn/SkyTab storefront restaurants through their Facebook page.

Most small restaurant sites publish no email (Nov 2026: 1,208 of 1,578 sites
gave none), but about 1 in 3 links its Facebook page, and 33 of 50 such pages
listed an email in a test on 2026-12-07, half of them gmail-type owner
addresses. Because the page is linked from the restaurant's own site, the
match is the restaurant's own, not a namesake.

  links   fetch each site's homepage (free) and keep its Facebook page link
  scrape  apify~facebook-pages-scraper on links not yet scraped
          (live price 2026-12-07: $0.0082 a page on our Bronze plan),
          hard-capped; phone numbers in the output are never stored

  python pipeline/storefront_facebook.py links
  python pipeline/storefront_facebook.py scrape --dry-run
  python pipeline/storefront_facebook.py scrape

Output: build/storefront_fb_links.csv, build/storefront_fb_emails.csv.
Not verified: MillionVerifier comes next and needs Ahmed's yes.
"""
import argparse
import concurrent.futures as cf
import csv
import os
import re
import time

import sys

import requests
import socket
import urllib3.util.connection
urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET   # IPv6 is broken here, see restaurant_email.py

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = [os.path.join(ROOT, 'build', 'storefronts_emails_run%s.csv' % n) for n in ('1', '2', '4')]
LINKS = os.path.join(ROOT, 'build', 'storefront_fb_links.csv')
EMAILS = os.path.join(ROOT, 'build', 'storefront_fb_emails.csv')
TEST = os.path.join(ROOT, 'build', 'storefront_fb_test_2026-12-07.csv')
# every page ever sent to Apify, with or without an email, so none is paid for twice
SCRAPED = os.path.join(ROOT, 'build', 'storefront_fb_scraped.txt')
ACTOR = 'apify~facebook-pages-scraper'
PRICE = 0.0082
BAD = {'sharer', 'sharer.php', 'share.php', 'plugins', 'tr', 'dialog', 'groups', 'events', 'login',
       'policy', 'privacy', 'help', 'watch', 'photo.php', 'pages', 'hashtag', 'business'}
LINK_COLS = ['platform', 'name', 'city', 'website', 'facebook']
EMAIL_COLS = ['platform', 'name', 'city', 'website', 'facebook', 'email', 'email_source']


def token():
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('APIFY_TOKEN='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('APIFY_TOKEN missing')


def read(path):
    return list(csv.DictReader(open(path, encoding='utf-8'))) if os.path.exists(path) else []


def norm(u):
    return (u or '').lower().replace('://m.', '://www.').replace('http://', 'https://').rstrip('/')


def fb_link(site):
    try:
        h = requests.get(site, timeout=15, headers={'User-Agent': 'Mozilla/5.0'}).text
    except Exception:
        return None
    for m in re.finditer(r'https?://(?:www\.|m\.)?facebook\.com/([A-Za-z0-9.\-_/%?=&]+)', h):
        u = m.group(0)
        if 'profile.php?id=' in u:
            return u.split('&')[0]
        first = m.group(1).split('?')[0].strip('/').split('/')[0]
        if first and first.lower() not in BAD and not first.endswith('.php') \
                and not re.fullmatch(r'\d{1,5}', first):
            return 'https://www.facebook.com/' + first
    return None


def links():
    stores = []
    for f in SRC:
        stores += [r for r in read(f) if not r['rest_email'].strip() and r['website'].strip()]
    done = {r['website'] for r in read(LINKS)}
    todo = [r for r in stores if r['website'] not in done]
    print('%d no-email stores, %d already checked, %d to check' % (len(stores), len(done), len(todo)), flush=True)
    with cf.ThreadPoolExecutor(16) as ex:
        res = list(ex.map(lambda r: (r, fb_link(r['website'])), todo))
    new = [{'platform': r['platform'], 'name': r['name'], 'city': r['city'], 'website': r['website'],
            'facebook': u or ''} for r, u in res]
    rows = read(LINKS) + new
    with open(LINKS, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=LINK_COLS)
        w.writeheader()
        w.writerows(rows)
    print('checked %d, with a Facebook link: %d -> %s' % (len(rows), sum(1 for r in rows if r['facebook']), LINKS))


def get(url, **kw):
    # the connection here drops for a minute at a time (2026-12-07); the run
    # keeps going on Apify, so retry instead of dying and paying for a rerun
    for t in range(15):
        try:
            return requests.get(url, timeout=kw.pop('timeout', 60), **kw)
        except requests.RequestException:
            time.sleep(30)
    raise SystemExit('Apify unreachable; collect later with --run ' + url)


def scrape(dry, run_id=None):
    have = {norm(r['facebook']) for r in read(EMAILS) + read(TEST)}
    if os.path.exists(SCRAPED):
        have |= {norm(u) for u in open(SCRAPED, encoding='utf-8').read().split()}
    seen, todo = set(), []
    for r in read(LINKS):
        k = norm(r['facebook'])
        if k and k not in have and k not in seen:
            seen.add(k)
            todo.append(r)
    cap = round(len(todo) * PRICE * 1.25 + 0.1, 2)
    print('%d pages to scrape, about $%.2f, hard cap $%.2f' % (len(todo), len(todo) * PRICE, cap))
    if dry or not todo:
        return
    tok = token()
    if not run_id:
        run_id = requests.post('https://api.apify.com/v2/acts/%s/runs' % ACTOR, params={'token': tok, 'maxTotalChargeUsd': cap},
                               json={'startUrls': [{'url': r['facebook']} for r in todo]}, timeout=60).json()['data']['id']
    print('run', run_id, flush=True)
    with open(SCRAPED, 'a', encoding='utf-8') as f:
        f.writelines(r['facebook'] + '\n' for r in todo)
    while True:
        st = get('https://api.apify.com/v2/actor-runs/%s' % run_id, params={'token': tok}).json()['data']
        if st['status'] not in ('READY', 'RUNNING'):
            break
        time.sleep(20)
    print('status', st['status'], 'cost $%.2f' % (st.get('usageTotalUsd') or 0), flush=True)
    items = get('https://api.apify.com/v2/datasets/%s/items' % st['defaultDatasetId'],
                params={'token': tok, 'clean': 1}, timeout=180).json()
    by = {norm(r['facebook']): r for r in todo}
    out = read(EMAILS)
    for it in items:
        e = (it.get('email') or '').strip()
        r = by.get(norm(it.get('facebookUrl') or it.get('url') or it.get('pageUrl')))
        if e and r:
            out.append({'platform': r['platform'], 'name': r['name'], 'city': r['city'], 'website': r['website'],
                        'facebook': r['facebook'], 'email': e, 'email_source': 'facebook page linked from own site'})
    with open(EMAILS, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=EMAIL_COLS)
        w.writeheader()
        w.writerows(out)
    print('pages returned %d, emails now %d -> %s' % (len(items), len(out), EMAILS))


VERIFIED = os.path.join(ROOT, 'build', 'storefront_fb_all_2026-12-07_verified.csv')   # --verified overrides
READY = os.path.join(ROOT, 'build', 'storefront_fb_ready.csv')
SHARED = ('franchis', 'corporate', 'careers', 'jobs', 'hr', 'marketing', 'press', 'media', 'donations',
          'sponsor', 'noreply', 'no-reply')


def prep(verified=None):
    """MV-ok rows -> checked upload list. Every drop is printed with its reason."""
    import collections
    import json
    from urllib.parse import urlparse
    sys.path.insert(0, HERE)
    import storefront_leads as SL
    import upload_storefront_so as UP
    import hubspot_age as HA
    import runway_report as RR
    src = {}
    for f in SRC:
        for r in read(f):
            src.setdefault(r['website'], r)
    rows = [r for r in read(verified or VERIFIED) if r['mv_result'] == 'ok']
    held_e, held_d = SL.held()
    inst_e, inst_d = set(), set()
    for t in range(10):
        try:
            camps = RR.paged('/api/v2/campaigns')
            break
        except Exception:
            time.sleep(30)
    else:
        raise SystemExit('Instantly unreachable, nothing written')
    for c in camps:
        for t in range(6):
            try:
                leads = RR.campaign_leads(c['id'])
                break
            except Exception:
                time.sleep(20)
        else:
            raise SystemExit('Instantly unreachable, nothing written')
        for x in leads:
            inst_e.add((x.get('email') or '').lower())
            d = SL.norm(urlparse(x.get('website') or '').netloc or x.get('company_domain') or '')
            if d and '.' in d:
                inst_d.add(d)
    drops, keep, seen_d = collections.Counter(), [], set()
    for r in rows:
        e = r['email'].lower()
        s = src.get(r['website'], {})
        dom = SL.norm(urlparse(r['website']).netloc)
        local = e.split('@')[0]
        city = s.get('city') or r.get('city') or ''
        name = UP.clean(r['name'], city.split(',')[0])
        why = ''
        if e in held_e or e in inst_e:
            why = 'email already held or in Instantly'
        elif dom in held_d or dom in inst_d:
            why = 'business already held or in Instantly'
        elif dom in seen_d:
            why = 'second email for the same business'
        elif any(t in re.split(r'[-._+0-9]+', local) or local.startswith(t) for t in SHARED):
            why = 'shared or head-office inbox (%s)' % local
        elif not name:
            why = 'name empty or just the city'
        elif re.search(r'[|{}]|\.\.|  ', name):
            why = 'name needs a hand fix: %s' % name
        if why:
            drops[why.split(':')[0].split(' (')[0]] += 1
            print('drop  %-34s %-28s %s' % (e[:34], (r['name'] or '')[:28], why))
            continue
        how, ev = SL.check_site({'website': r['website'], 'platform': r['platform'],
                                 'storefront': s.get('storefront', ''), 'city': city})
        if not how:
            drops['site does not show the POS or the city'] += 1
            print('drop  %-34s %-28s site does not back the match' % (e[:34], (r['name'] or '')[:28]))
            continue
        seen_d.add(dom)
        st = city.split(',')[1].strip() if ',' in city else ''
        keep.append({'email': e, 'source': 'pos_storefront', 'restaurant': name, 'city': city.split(',')[0],
                     'state': st, 'website': r['website'], 'pos_vendor': SL.VENDOR[r['platform']],
                     'pos_evidence': ('%s | site %s: %s | email from %s' % (s.get('storefront', ''), how, ev,
                                                                             r['facebook']))[:300],
                     'site_match': how, 'hubspot': ''})
    hs = SL.hubspot([k['email'] for k in keep]) if keep else {}
    final = []
    for k in keep:
        h = hs.get(k['email'])
        # Ahmed 2026-12-08: a HubSpot contact at lead/blank stage with no deal is
        # mailed now (no 6-month wait); only a later stage or a deal blocks
        if h and not ((h.get('lifecyclestage') or '') in HA.OPEN_STAGES and (h.get('deals') or '0') in ('', '0')):
            drops['live in HubSpot'] += 1
            print('drop  %-34s %-28s HubSpot %s, deals %s' % (k['email'][:34], k['restaurant'][:28],
                                                            h['lifecyclestage'], h['deals']))
            continue
        k['hubspot'] = '' if not h else 'lead, no deal'
        final.append(k)
    with open(READY, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(final[0].keys()))
        w.writeheader()
        w.writerows(final)
    print('\n%d ok in, %d ready -> %s' % (len(rows), len(final), READY))
    print('drops:', dict(drops))
    print('site match:', collections.Counter(k['site_match'] for k in final))
    print('names:', sorted(k['restaurant'] for k in final))


if __name__ == '__main__':
    import sys
    ap = argparse.ArgumentParser()
    ap.add_argument('step', choices=['links', 'scrape', 'prep'])
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--run', help='collect an Apify run already started (no new spend)')
    ap.add_argument('--verified', help='MillionVerifier output to prep (default VERIFIED)')
    a = ap.parse_args()
    links() if a.step == 'links' else prep(a.verified) if a.step == 'prep' else scrape(a.dry_run, a.run)
