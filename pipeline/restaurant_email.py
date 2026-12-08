"""The restaurant approach: get an email from the business, not from the entity.

Use this when the operator is not reachable through the LLC. It is the PRIMARY
route for independents and a fallback for franchise operators who run their own
site.

Why it works where domain-guessing fails: this never guesses a domain. It finds
the actual restaurant, follows its real website, and reads the contact details
off the page. A guess like "Capstone Hospitality Group" -> capstone-hospitality.com
lands on a private-club sales firm (verified 2026-09-06, wrong company). Reading
a site you arrived at through the restaurant's own listing cannot do that.

Confidence is graded, never assumed:
    owner_direct  a personal mailbox on the business domain (jane@thespot.com)
    business      a role mailbox (info@, contact@, catering@)
    freemail      the business publishes a gmail/yahoo address (very common for
                  independents, and it is usually the owner's real inbox)
    none          no email published

  python restaurant_email.py in.csv --name-col dba --city-col city -o out.csv
  python restaurant_email.py --site https://example-restaurant.com
"""
import argparse
import csv
import re
import sys
import time
from urllib.parse import urljoin, urlparse

import requests
import socket
import urllib3.util.connection

# IPv6 is broken on Ahmed's connection: Python tried it first and waited 10s on
# every page before falling back (11s vs 1s a page, found 2026-12-08), which
# made a 573-site scrape run 8+ hours and the cash scan miss half its sites.
urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'}
EMAIL = re.compile(r'[A-Za-z0-9._%+-]{2,40}@[A-Za-z0-9.-]{2,45}\.[A-Za-z]{2,12}')
ROLE = {'info', 'contact', 'hello', 'catering', 'events', 'office', 'admin',
        'orders', 'reservations', 'management', 'manager', 'hr', 'jobs',
        'careers', 'service', 'support', 'help', 'sales', 'inquiries',
        'guestservices', 'customerservice', 'feedback', 'general', 'mail'}
JUNK = re.compile(r'(sentry|wixpress|example|yourdomain|godaddy|squarespace|'
                  r'\.png|\.jpg|\.gif|\.webp|@2x|sentry\.io)', re.I)
from mail_domains import is_consumer, clean_address   # shared, see that module
import provenance
CONTACT_PATHS = ['', '/contact', '/contact-us', '/contactus', '/about',
                 '/about-us', '/catering', '/connect', '/info', '/franchise',
                 '/private-events', '/events', '/careers', '/reservations']


def fetch(url, timeout=10, deadline=20, cap=500000):
    """Fetch a page and actually give up when it says it will.

    requests' `timeout` is the gap between two reads, not a total. A server that
    dribbles one byte at a time satisfies it forever; one such site stalled a
    whole city's scan for half an hour. So the body is streamed against a wall
    clock and a byte cap.
    """
    started = time.time()
    r = None
    try:
        r = requests.get(url, headers=UA, timeout=timeout, allow_redirects=True,
                         stream=True)
        if r.status_code >= 300:
            return ''
        if 'html' not in (r.headers.get('Content-Type') or ''):
            return ''
        chunks, total = [], 0
        for chunk in r.iter_content(16384):
            chunks.append(chunk)
            total += len(chunk)
            if total >= cap or time.time() - started > deadline:
                break
        return b''.join(chunks).decode(r.encoding or 'utf-8', 'ignore')
    except Exception:
        return ''
    finally:
        if r is not None:
            try:
                r.close()
            except Exception:
                pass


LINK_WORDS = re.compile(r'(contact|about|catering|event|private|reserv|inquir|'
                        r'connect|team|info|careers|jobs|press|franchis)', re.I)


STYLE = re.compile(r'<style[^>]*>.*?</style>|/\*.*?\*/', re.I | re.S)


class Found(dict):
    """email -> grade, as before, plus .prov: email -> (page url, notice).
    A dict subclass so every caller that reads grades keeps working."""
    def __init__(self):
        super().__init__()
        self.prov = {}


def _cf_decode(hx):
    """Decode a Cloudflare-protected address: first byte is the XOR key."""
    try:
        k = int(hx[:2], 16)
        return ''.join(chr(int(hx[i:i + 2], 16) ^ k) for i in range(2, len(hx), 2))
    except ValueError:
        return ''


def _harvest(html, host, found, url=''):
    """mailto: links first, then the visible text, but never the stylesheets.

    Web fonts carry their author's address in a copyright comment, and this used
    to adopt it as the restaurant's. Buenos Aires Grill was filed under
    impallari@gmail.com, who designs typefaces for Google Fonts, and Boochmania
    under the author of Old Standard. Both sat inside a CSS block.

    So a consumer mailbox only counts when it appears in a mailto: link, which
    is somebody asking to be contacted. An address on the business's own domain
    is safe either way, because a font author does not own that domain.
    """
    linked = set()
    before = set(found)
    for m in re.findall(r'mailto:([^"\'?>\s]+)', html, re.I):   # most reliable
        linked.add(m.strip().strip('.').lower())
        _add(found, m, host, linked=True)
    # Cloudflare "email protection" hides addresses as a hex blob (data-cfemail
    # or /cdn-cgi/l/email-protection#<hex>); the page shows "[email protected]".
    # Added 2026-11-25: many restaurant sites sit behind Cloudflare.
    for hx in re.findall(r'(?:data-cfemail="|email-protection#)([0-9a-fA-F]{6,})', html):
        m = _cf_decode(hx)
        if m and '@' in m:
            linked.add(m.lower())
            _add(found, m, host, linked=True)
    for m in EMAIL.findall(STYLE.sub(' ', html)):
        _add(found, m, host, linked=m.strip().strip('.').lower() in linked)
    if hasattr(found, 'prov'):
        notice = provenance.notice_on(html)
        for e in set(found) - before:
            found.prov[e] = (url, notice)



def _contact_links(html, base):
    """Follow the site's OWN contact links instead of guessing paths. Guessed
    paths miss anything with a non-standard URL, which is most restaurant sites."""
    out = []
    for href, text in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.{0,80}?)</a>',
                                 html, re.I | re.S):
        if href.lower().startswith(('mailto:', 'tel:', 'javascript:')):
            continue
        if LINK_WORDS.search(href) or LINK_WORDS.search(re.sub(r'<[^>]+>', '', text)):
            u = urljoin(base, href)
            if urlparse(u).netloc.lower().replace('www.', '') == \
               urlparse(base).netloc.lower().replace('www.', '') and u not in out:
                out.append(u)
    return out[:6]


def emails_on_site(base):
    """Homepage, then the site's own contact-ish links, then a few guessed paths.
    Collects from every page and returns the best, rather than stopping at the
    first page that yields anything."""
    if not base.startswith('http'):
        base = 'https://' + base
    host = urlparse(base).netloc.lower().replace('www.', '')
    found = Found()
    home = fetch(base)
    if home:
        _harvest(home, host, found, base)
        for u in _contact_links(home, base):
            h = fetch(u)
            if h:
                _harvest(h, host, found, u)
            if any(g == 'owner_direct' for g in found.values()):
                return found
            time.sleep(0.15)
    if not found:
        for path in CONTACT_PATHS[1:]:
            h = fetch(urljoin(base, path))
            if h:
                _harvest(h, host, found, urljoin(base, path))
            if found:
                break
            time.sleep(0.15)
    return found


# Escape sequences that leak out of page source and glue themselves to the
# front of an address. juiceland.com published contact@juiceland.com inside a
# JSON blob, and the regex pulled out "u003econtact@juiceland.com" (2026-10-29):
# > is an escaped ">". The mangled copy then WON pick_best, because the
# junk prefix made a role inbox look like a personal mailbox. Stripped before
# anything grades it.
_ESCAPED = re.compile(r'^(?:u[0-9a-f]{4}|x[0-9a-f]{2}|amp|lt|gt|quot|nbsp|039|'
                      r'[0-9]{2,4})+', re.I)


def _add(found, raw, host, linked=False):
    e = clean_address(raw)
    if e:
        local, _, dom = e.partition('@')
        stripped = _ESCAPED.sub('', local)
        # only accept the strip if something is left that still looks like a
        # local part; "u003e" alone must not become an empty address
        if stripped and stripped != local and len(stripped) >= 2:
            e = stripped + '@' + dom
    if not e or '@' not in e or JUNK.search(e) or len(e) > 60 or e in found:
        return
    dom = e.split('@')[-1]
    local = e.split('@')[0]
    if is_consumer(dom):
        if not linked:
            return              # see _harvest: unlinked consumer mail is noise
        grade = 'freemail'
    elif dom == host or host.split('.')[0] in dom:
        grade = 'business' if local in ROLE else 'owner_direct'
    else:
        return                          # an email on some other company's domain
    found[e] = grade


BEST = ['owner_direct', 'business', 'freemail']


def pick_best(found):
    for g in BEST:
        for e, gg in found.items():
            if gg == g:
                return e, g
    return '', 'none'


def provenance_of(found, email, prefix=''):
    """The provenance columns for the address pick_best chose. Blank when
    nothing was found, so a row without an email does not claim a source."""
    if not email:
        return provenance.blank(prefix)
    url, notice = getattr(found, 'prov', {}).get(email, ('', 'unchecked'))
    path = urlparse(url).path.strip('/')
    page = ('home' if not path else
            'contact_page' if LINK_WORDS.search(path) else 'other_page')
    return provenance.stamp(url, 'site:' + page, notice, prefix=prefix)


def find_site(name, city, state, serper_key):
    """Locate the restaurant's own site. Needs a SERP key; skip if absent."""
    if not serper_key:
        return ''
    q = '{} {} {} restaurant official site'.format(name, city, state).strip()
    try:
        r = requests.post('https://google.serper.dev/search',
                          headers={'X-API-KEY': serper_key,
                                   'Content-Type': 'application/json'},
                          json={'q': q, 'num': 8}, timeout=40)
        if r.status_code >= 300:
            return ''
        # Anything that is somebody else's platform rather than the
        # restaurant's own site. Returning one of these is worse than
        # returning nothing: the scraper then reads an email off it and
        # attaches a stranger's address to this row. Extended 2026-10-31
        # after a 22-row probe handed back postmates.com for "Dragonfly"
        # and places.singleplatform.com for "MISCUES SPORTS BAR".
        SKIP = ('yelp.', 'tripadvisor.', 'facebook.', 'instagram.', 'grubhub.',
                'doordash.', 'ubereats.', 'seamless.', 'opentable.', 'zomato.',
                'mapquest.', 'yellowpages.', 'linkedin.', 'wikipedia.',
                'toasttab.', 'clover.', 'square.site',
                'postmates.', 'singleplatform.', 'slicelife.', 'slice.',
                'menufy.', 'chownow.', 'spoton.', 'skytab.', 'popmenu.',
                'bentobox', 'olo.com', 'allmenus.', 'menupix.', 'zmenu.',
                'restaurantji.', 'tripadvisor', 'foursquare.', 'nextdoor.',
                'groupon.', 'ezcater.', 'beyondmenu.', 'orderup.',
                'twitter.', 'x.com', 'tiktok.', 'youtube.', 'pinterest.',
                'indeed.', 'glassdoor.', 'bbb.org', 'chamberofcommerce.',
                'apple.com', 'google.com', 'bing.com', 'amazon.')
        for it in (r.json() or {}).get('organic', []):
            link = it.get('link', '')
            host = urlparse(link).netloc.lower()
            if any(s in host for s in SKIP):
                continue
            return '{}://{}'.format(urlparse(link).scheme or 'https', host)
    except Exception:
        pass
    return ''


def main():
    import os
    ap = argparse.ArgumentParser()
    ap.add_argument('infile', nargs='?')
    ap.add_argument('--site', help='test one website directly')
    ap.add_argument('--name-col', default='dba')
    ap.add_argument('--city-col', default='city')
    ap.add_argument('--state-col', default='state')
    ap.add_argument('--site-col', default='website')
    ap.add_argument('-o', '--out', default='restaurant_emails.csv')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=1, help='sites checked at once (free; 16 is fine)')
    a = ap.parse_args()

    if a.site:
        found = emails_on_site(a.site)
        e, g = pick_best(found)
        print('all found:', found or '(none)')
        print('best: {}  [{}]'.format(e or '(none)', g))
        return

    if not a.infile:
        sys.exit('need a CSV or --site')

    serper = os.environ.get('SERPER_API_KEY', '')
    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    done = hits = 0
    if a.workers > 1:
        # one site at a time took 8+ hours for 573 sites on a slow line (2026-12-08)
        import concurrent.futures as cf
        todo = [r for r in rows[:a.limit or None] if r.get(a.site_col)]
        for r in rows:
            if not r.get(a.site_col):
                r['rest_email'], r['rest_email_grade'] = '', 'no site'
        with cf.ThreadPoolExecutor(a.workers) as ex:
            futs = {ex.submit(lambda s: pick_best(emails_on_site(s)), r[a.site_col]): r for r in todo}
            for fut in cf.as_completed(futs):
                r = futs[fut]
                try:
                    e, g = fut.result()
                except Exception:
                    e, g = '', 'error'
                r['rest_email'], r['rest_email_grade'] = e, g
                hits += bool(e)
                done += 1
                if done % 25 == 0:
                    print('  {} of {} checked, {} with an email'.format(done, len(todo), hits), flush=True)
        rows = rows[:a.limit or None]
    for r in ([] if a.workers > 1 else rows):
        if a.limit and done >= a.limit:
            break
        site = r.get(a.site_col, '')
        if not site:
            site = find_site(r.get(a.name_col, ''), r.get(a.city_col, ''),
                             r.get(a.state_col, ''), serper)
            r[a.site_col] = site
        if not site:
            r['rest_email'], r['rest_email_grade'] = '', 'no site'
            done += 1
            continue
        e, g = pick_best(emails_on_site(site))
        r['rest_email'], r['rest_email_grade'] = e, g
        if e:
            hits += 1
        done += 1
        if done % 10 == 0:
            print('  {} checked, {} with an email ({:.0%})'.format(
                done, hits, hits / done), flush=True)

    fields = list(rows[0].keys())
    for extra in (a.site_col, 'rest_email', 'rest_email_grade'):
        if extra not in fields:
            fields.append(extra)
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    print('\n{} checked, {} with an email ({:.0%}) -> {}'.format(
        done, hits, hits / max(1, done), a.out))


if __name__ == '__main__':
    main()
