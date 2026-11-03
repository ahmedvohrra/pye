"""Find the owner's name on the restaurant's own About or Team page.

The phone tools need a person. BetterContact and FullEnrich both take
first_name + last_name + company and neither will look up "whoever owns this
taqueria", so our ceiling for paid phone enrichment is however many rows carry
a human name. That is 213 of 1,432, and Jegil has been told the number grows
rather than sits at 213. This is how it grows.

Restaurants write the owner's name themselves, on About, Our Story and Meet the
Team. We already open those sites for POS and for phone numbers, so the page
fetch is the only cost and there is no provider involved.

The danger here is different from the phone scan. A wrong phone number wastes a
call; a wrong NAME goes into the greeting of a cold email and into a paid
lookup, so it is wrong twice and visible to the prospect. So a name is only
taken when an ownership word sits next to it:

  jsonld      schema.org founder, verbatim from the site's own markup
  titled      "Owner, Maria Lopez" or "Maria Lopez, Owner" within a few words
  founded     "founded by Maria Lopez", "started by", "opened by"

Everything else on the page is ignored, including names in isolation. A chef, a
supplier, a neighbourhood namesake and a photo caption all look like names and
none of them own the business.

Every hit records the exact sentence it came from, so a human can check it the
same way the POS evidence column is checked.

Resumable: every site read is appended as it finishes, hits and misses both.

  python name_scan.py                every send-ready row with no name
  python name_scan.py --limit 25     a slice, to sanity-check first
"""
import argparse
import collections
import csv
import html
import json
import os
import re
import sys
import concurrent.futures as cf
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402
from sendable import sendable                                # noqa: E402

OUT = os.path.join(ROOT, 'data', 'locations', 'site_names.csv')
COLS = ['website', 'first_name', 'last_name', 'role', 'method', 'evidence',
        'outcome']

PATHS = ['/about', '/about-us', '/our-story', '/story', '/team', '/our-team',
         '/meet-the-team', '/owner', '/history', '/who-we-are']

# The role is matched case-insensitively, the NAME is not. They cannot share a
# re.I flag: with re.I on the whole pattern [A-Z] also matches lowercase, which
# is how "co-founder John Sobeck passes away" yielded the name "John passes"
# and "Owner, Maria Lopez has run" yielded "Maria Lopez has". Inline (?i:...)
# keeps the case rule where it belongs.
ROLE = (r'(?i:owner|co-owner|founder|co-founder|proprietor|president|'
        r'managing partner|managing director|chief executive|ceo|'
        r'general manager|operator|franchisee)')

# Exactly two name words, with an optional particle between. The third optional
# word was dropped: real three-part names are rarer than three-word false
# positives, and it was the other half of "John Sobeck Passes", which a
# title-cased headline matches even with the case rule fixed.
# A single name word. The inner (?:[A-Z][a-z]+)* is what carries McElroy and
# MacDonald: without it [A-Z][a-z]+ stopped at the second capital and produced
# the surname "Mc".
WORD = r"[A-Z][a-z]*(?:['\-]?[A-Z][a-z]+)*"
NAME = (r"(?:%s)"
        r"(?:\s+(?:de|del|da|di|van|von|la|le|bin|al))?"
        r"\s+(?:%s)" % (WORD, WORD))

# A capitalised word that follows a first name but is not a surname. Headlines
# and sentences supply these endlessly.
BAD_SECOND = {
    'passes', 'passed', 'away', 'has', 'have', 'had', 'and', 'met', 'says',
    'said', 'opens', 'opened', 'dies', 'died', 'joins', 'joined', 'named',
    'announces', 'celebrates', 'brings', 'takes', 'talks', 'shares', 'wins',
    'who', 'the', 'our', 'his', 'her', 'their', 'is', 'was', 'were', 'will',
    'started', 'started', 'runs', 'ran', 'owns', 'owned', 'serves', 'served',
    'about', 'from', 'with', 'team', 'story', 'family', 'restaurant', 'kitchen',
}

# Second words that name a group or a trade, not a person. These sit in
# restaurant names constantly: Peruvian Brothers, Hermanos Taqueria, Two Sisters
# Bakery.
COLLECTIVE = {
    'brothers', 'brother', 'sisters', 'sister', 'sons', 'son', 'daughters',
    'bros', 'hermanos', 'partners', 'company', 'co', 'group', 'holdings',
    'enterprises', 'kitchen', 'kitchens', 'cafe', 'bakery', 'grill', 'bar',
    'pizza', 'tacos', 'taqueria', 'bistro', 'eatery', 'foods', 'catering',
}

# A first word that is a title, not a given name. "Chef Mak" and "Chef
# Salvatore" are how a kitchen introduces someone, and neither half is the
# legal name a phone provider will match on.
TITLE_WORD = {'chef', 'dr', 'doctor', 'mr', 'mrs', 'ms', 'miss', 'sir',
              'madam', 'coach', 'uncle', 'aunt', 'papa', 'mama', 'grandma',
              'grandpa'}

# Page furniture and marketing text that happens to be two capitalised words.
# All of these came out of the first full run: a login link, a cookie banner,
# an Instagram footer credit, a web agency's byline, and lorem ipsum.
WEB_NOISE = {
    'log', 'login', 'sign', 'signin', 'signup', 'read', 'powered', 'instagram',
    'facebook', 'twitter', 'order', 'menu', 'book', 'gift', 'contact', 'home',
    'time', 'out', 'single', 'origin', 'media', 'creations', 'designs',
    'studios', 'solutions', 'church', 'governor', 'yet', 'now', 'here',
    # lorem ipsum, which several template sites still ship with
    'lorem', 'ipsum', 'dolor', 'molestiae', 'expedita', 'voluptatem',
    'consectetur', 'adipiscing', 'eiusmod', 'tempor',
}

PATTERNS = [
    ('titled',  re.compile(r'(%s)[\s,:\-|]{1,4}(%s)' % (ROLE, NAME))),
    # The separator must be a comma, a pipe, or a dash with spaces around it.
    # A bare dash let "Chicken Shack Co-Founder" parse as the name "Shack Co"
    # followed by the role "Founder".
    ('titled',  re.compile(r'(%s)\s*(?:[,|]|\s[-–]\s)\s*(%s)' % (NAME, ROLE))),
    ('founded', re.compile(r'(?:founded|started|opened|established|created|'
                           r'run|owned)\s+by\s+(%s)' % NAME)),
]

# Words that pass the capitalised-name shape but are not a person.
NOT_A_PERSON = {
    'new york', 'los angeles', 'san diego', 'san francisco', 'las vegas',
    'north america', 'united states', 'our team', 'the team', 'our story',
    'our family', 'the family', 'order online', 'gift cards', 'contact us',
    'privacy policy', 'terms of service', 'all rights', 'main street',
    'food truck', 'happy hour', 'customer service', 'read more', 'learn more',
    'grand opening', 'coming soon', 'catering menu', 'private events',
}


def host(u):
    if not u:
        return ''
    try:
        h = urlparse(u if '://' in u else 'http://' + u).netloc.lower()
    except ValueError:
        return ''
    return h[4:] if h.startswith('www.') else h


def plausible(name):
    low = ' '.join(name.split()).lower()
    if low in NOT_A_PERSON:
        return False
    bits = name.split()
    if len(bits) < 2 or len(bits) > 3:
        return False
    if bits[-1].lower() in BAD_SECOND or bits[0].lower() in BAD_SECOND:
        return False
    # Neither half may be a role. "Karen Conn, Proprietor" parsed as the name
    # "Conn Proprietor", which is a surname glued to a job title.
    if any(re.fullmatch(ROLE, b) for b in bits):
        return False
    # Nor a word that describes a group rather than a person. "Peruvian
    # Brothers" is the restaurant; the owner further down the page was
    # Giuseppe Lanzone.
    if bits[-1].lower() in COLLECTIVE:
        return False
    # a two-letter "surname" is usually a state code off a scraped table
    if any(len(b) < 2 for b in bits):
        return False
    return True


def split_name(name):
    bits = [b for b in name.split() if b.lower() not in
            ('de', 'del', 'da', 'di', 'van', 'von', 'la', 'le', 'bin', 'al')]
    return bits[0], bits[-1]


def from_jsonld(doc):
    """schema.org founder, which the site published about itself."""
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>',
                            doc, re.S | re.I):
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
                stack += [v for v in node.values() if isinstance(v, (dict, list))]
                f = node.get('founder') or node.get('founders')
                for cand in (f if isinstance(f, list) else [f]):
                    nm = cand.get('name') if isinstance(cand, dict) else cand
                    if isinstance(nm, str) and plausible(nm.strip()):
                        return nm.strip(), 'schema.org founder: %s' % nm.strip()
    return None, ''


def text_of(doc):
    t = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', doc, flags=re.S | re.I)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', html.unescape(t))


def read(site):
    base = site.rstrip('/')
    pages = []
    home = P.fetch(site, timeout=12, deadline=28)
    if not home:
        return {'website': site, 'outcome': 'unreachable'}
    pages.append(home)
    for p in PATHS:
        h = P.fetch(base + p, timeout=9, deadline=20)
        if h:
            pages.append(h)
            if len(pages) >= 4:
                break

    for doc in pages:
        nm, ev = from_jsonld(doc)
        if nm:
            f, l = split_name(nm)
            return {'website': site, 'first_name': f, 'last_name': l,
                    'role': 'founder', 'method': 'jsonld',
                    'evidence': ev[:240], 'outcome': 'found'}

    for doc in pages:
        txt = text_of(doc)
        for method, pat in PATTERNS:
            for m in pat.finditer(txt):
                groups = [g for g in m.groups() if g]
                # A role can look like a name: "Our General Manager, Priya
                # Raman" offered both, and taking the first plausible group
                # returned "General Manager" as the person.
                name = next((g for g in groups
                             if plausible(g) and not re.fullmatch(ROLE, g)),
                            None)
                if not name:
                    continue
                role = next((g for g in groups
                             if g is not name and re.fullmatch(ROLE, g)),
                            'owner')
                f, l = split_name(name)
                lo = max(0, m.start() - 60)
                return {'website': site, 'first_name': f, 'last_name': l,
                        'role': role.lower(), 'method': method,
                        'evidence': txt[lo:m.end() + 60].strip()[:240],
                        'outcome': 'found'}

    return {'website': site, 'outcome': 'reachable, no owner named'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=16)
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r) and r.get('website')]
    want = [r for r in rows if not ((r.get('first_name') or '').strip()
                                    and (r.get('last_name') or '').strip())]

    done = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT, encoding='utf-8-sig')):
            done.add(host(r.get('website')))

    todo, seen = [], set()
    for r in want:
        h = host(r['website'])
        if h and h not in done and h not in seen:
            seen.add(h)
            todo.append(r['website'])
    if a.limit:
        todo = todo[:a.limit]

    print('%d send-ready with a site, %d have no name, %d sites to read (%d done)'
          % (len(rows), len(want), len(todo), len(done)), flush=True)
    if not todo:
        return

    new = not os.path.exists(OUT)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
    if new:
        w.writeheader()

    tally, meth, n = collections.Counter(), collections.Counter(), 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(read, s): s for s in todo}
        for f in cf.as_completed(futs):
            try:
                row = f.result()
            except Exception as e:
                row = {'website': futs[f],
                       'outcome': 'error: %s' % type(e).__name__}
            w.writerow(row)
            fh.flush()
            n += 1
            tally[row['outcome']] += 1
            if row.get('method'):
                meth[row['method']] += 1
            if n % 50 == 0:
                print('  %d/%d  %s' % (n, len(todo), dict(tally)), flush=True)
    fh.close()

    print('\n%d sites read' % n)
    for k, c in tally.most_common():
        print('  %-34s %5d  %5.1f%%' % (k, c, 100.0 * c / max(n, 1)))
    if meth:
        print('\nhow the name was found:')
        for k, c in meth.most_common():
            print('  %-10s %5d' % (k, c))


if __name__ == '__main__':
    main()
