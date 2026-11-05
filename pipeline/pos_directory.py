"""Find restaurants by searching for the POS they already run.

Every other source we have works the same way round: start from a list of
restaurants, fetch each site, and read off the POS. That can only ever find
POS customers who were already on a list, which is why we hold 1,809 rows on
Toast and Square and 72 on SpotOn and SkyTab. The big vendors dominate any
list, so the search finds them.

This runs it backwards. A restaurant on SpotOn links out to
order.spoton.com from its own site, and a restaurant on SkyTab links to
online.skytab.com. That link is the POS evidence, and search engines have
already indexed it. So we ask the index who links to those domains, and get
back restaurants we have never seen.

It matters for these two vendors specifically because Jegil's rule accepts
Shift4 and SpotOn at ANY size. Every restaurant this finds is qualified the
moment it is found, with no location count and no rule change.

Verified by hand on 2026-10-19 before any of this was written: about 1,590
indexed results for order.spoton.com and 2,580 for online.skytab.com, and the
four restaurants sampled (Cafe Tempo Coffeehouse, Morea Steakhouse, Hillside
Hangout, Trezo Mare) were all absent from our 5,558 known hosts.

A single query returns at most 100 results, so one query per vendor would cap
out far below what is indexed. The queries are therefore split by state,
which both raises the ceiling and spreads the results across the country
instead of whichever cities the index happens to favour.

Needs a SERP key, free tier is 2,500 queries and this run costs about 200:
    export SERPER_API_KEY=...

  python pos_directory.py --dry-run     show the queries, call nothing
  python pos_directory.py --limit 4     a few queries, to sanity-check
  python pos_directory.py               the full sweep
  python pos_directory.py --from-urls f.txt   offline, from pasted links
"""
import argparse
import collections
import csv
import io
import os
import re
import sys
import time
from urllib.parse import urlparse

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
OUT = os.path.join(ROOT, 'data', 'locations', 'pos_directory_candidates.csv')
MASTER = os.path.join(ROOT, 'master_with_copy.csv')

# The ordering domains, and the POS each one proves. Taken from the evidence
# strings on rows we already hold, not from the vendors' marketing.
MARKERS = {
    'order.spoton.com':   'SpotOn',
    'online.skytab.com':  'SkyTab',
    'skytab.online':      'SkyTab',
    # Shift4 Dine ordering host after the 2026-05-12 rename; not yet live
    # on 2026-11-04, so expect few results until restaurants migrate
    'olo.shift4.com':     'SkyTab',
    'services.shift4.com': 'Shift4',
}

# TRIED AND REMOVED, 2026-11-02. Do not add these back without reading this.
#
# Jegil's rule takes every Shift4 brand at any size and the master holds one
# row between Harbortouch, POSitouch, Future POS and Restaurant Manager, so
# harbortouchonlineordering.com looked like an obvious gap. A 150-query
# sweep returned 447 distinct hosts and 435 of them were "new".
#
# Every one was a false positive. NONE of the 447 mentioned harbortouch
# anywhere in the url or the title. What came back was the Alabama ABC
# Board, Instacart, H-E-B, weed delivery sites, Toast and Aloha ordering
# pages, and every business with "Harbor" in its name.
#
# The reason is the query form. These queries are unquoted, because the free
# plan refuses quoted phrases. "skytab" survives that as one rare token, so
# online.skytab.com works. harbortouchonlineordering.com is read as harbor +
# touch + online + ordering, all common words, and Google matches them
# separately. Same fault as the 137 rows once labelled Olo that were really
# Wix: matching without an anchor.
#
# A marker only works here if its distinctive part is a single rare token.
# Check that before spending credits:
#   'order.harbortouch.com'          not tried, same tokens, expect the same
#   'dine.shift4.com'                not tried, "dine" is a common word
# If these are ever worth another attempt, the result has to be filtered on
# the marker appearing in the url, which this run would have failed.

# Hosts that will come back and are not restaurants: the vendors themselves,
# their resellers and review sites, plus the usual aggregators.
VENDOR = re.compile(
    r'(^|\.)(spoton|skytab|shift4|shift4shop|skytab-pos|harbortouch|'
    r'posiouch|positouch|lighthousenetwork)\.(com|online|net)$', re.I)
JUNK = re.compile(
    r'(^|\.)(google|bing|duckduckgo|yelp|facebook|instagram|twitter|x|'
    r'tiktok|youtube|linkedin|tripadvisor|doordash|ubereats|grubhub|'
    r'postmates|seamless|opentable|resy|wikipedia|reddit|pinterest|'
    r'apple|play\.google|scamadviser|trustpilot|glassdoor|indeed|'
    r'zoominfo|crunchbase|bbb|yellowpages|mapquest)\.', re.I)

STATES = ['Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California',
          'Colorado', 'Connecticut', 'Delaware', 'Florida', 'Georgia',
          'Hawaii', 'Idaho', 'Illinois', 'Indiana', 'Iowa', 'Kansas',
          'Kentucky', 'Louisiana', 'Maine', 'Maryland', 'Massachusetts',
          'Michigan', 'Minnesota', 'Mississippi', 'Missouri', 'Montana',
          'Nebraska', 'Nevada', 'New Hampshire', 'New Jersey', 'New Mexico',
          'New York', 'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma',
          'Oregon', 'Pennsylvania', 'Rhode Island', 'South Carolina',
          'South Dakota', 'Tennessee', 'Texas', 'Utah', 'Vermont',
          'Virginia', 'Washington', 'West Virginia', 'Wisconsin', 'Wyoming']


# Measured against the live API on 2026-10-19, not assumed:
#   "online.skytab.com"          400, "Query pattern not allowed for free
#                                accounts" - quoted phrases are blocked
#   site:online.skytab.com       200 but 0 results, Google returns nothing
#                                for a site: query on these domains
#   online.skytab.com <words>    200 with real results  <- the one that works
#
# The free tier also caps at 10 results per query however many are asked for,
# so breadth has to come from many narrow queries rather than few wide ones.
QUALIFIERS = ['restaurant', 'menu', 'order online', 'pizza', 'cafe', 'grill',
              'bar and grill', 'coffee', 'deli', 'kitchen']


def queries():
    """Unquoted domain plus a qualifier, one per state per qualifier.

    Quoted exact-match is refused on the free plan and site: comes back
    empty, so the domain is given as a bare token and Google still ranks
    pages containing it.
    """
    out = []
    for dom in MARKERS:
        for st in STATES:
            for qual in QUALIFIERS[:3]:
                out.append(('%s %s %s' % (dom, qual, st), dom))
    return out


def serper(q, key, num=10):
    r = requests.post('https://google.serper.dev/search',
                      headers={'X-API-KEY': key,
                               'Content-Type': 'application/json'},
                      json={'q': q, 'num': num}, timeout=45)  # 10 results = 1 credit; asking 100 costs 2 and the free tier returns 10 regardless
    if r.status_code >= 300:
        return []
    j = r.json() or {}
    out = []
    for it in (j.get('organic') or []):
        out.append((it.get('link', ''), it.get('title', ''),
                    it.get('snippet', '')))
    return out


def host_of(url):
    try:
        h = (urlparse(url).hostname or '').lower()
    except Exception:
        return ''
    return h[4:] if h.startswith('www.') else h


def known_hosts():
    """Every host already in the master, so we only report what is new."""
    out = set()
    if not os.path.exists(MASTER):
        return out
    with io.open(MASTER, encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            for f in ('website', 'domain'):
                h = host_of(r.get(f) or '') or (r.get(f) or '').lower().strip()
                if h and '.' in h:
                    out.add(h[4:] if h.startswith('www.') else h)
    return out


GENERIC_TITLE = re.compile(
    r'^(online ordering|order online|skytab online|spoton|menu|home|'
    r'order|welcome)\b', re.I)


def clean_title(t):
    """The restaurant's name as the ordering page titles it.

    Titles arrive as "Bonita New Mexican and Mexican Restaurant",
    "Pecan Street Online Ordering" or just "Online Ordering". The last kind
    names nobody, so it comes back empty rather than inventing something.
    """
    t = re.sub(r'\s*[|\-–]\s*(online ordering|order online|skytab|spoton).*$',
               '', (t or '').strip(), flags=re.I)
    t = re.sub(r'\s+(online ordering|ordering)$', '', t, flags=re.I).strip()
    return '' if not t or GENERIC_TITLE.match(t) else t[:70]


def classify(url, marker):
    """A result is either the ordering page itself or a restaurant linking
    to it. The second is worth more: it gives us a site we can scrape."""
    h = host_of(url)
    if not h:
        return None
    if h == marker or h.endswith('.' + marker.split('.', 1)[-1]):
        return ('ordering-page', h)
    if VENDOR.search(h) or JUNK.search(h):
        return None
    return ('restaurant-site', h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--from-urls', help='a file of URLs, for offline testing')
    # Serper's balance is finite and a full sweep of every marker is 600
    # queries. --only runs one marker's share so a new host can be proved
    # before the rest of the budget goes on it.
    ap.add_argument('--only', action='append', default=[],
                    help='restrict to these marker domains')
    a = ap.parse_args()

    qs = queries()
    if a.only:
        qs = [(q, d) for q, d in qs if d in a.only]
    if a.limit:
        qs = qs[:a.limit]
    print('%d queries planned, about %d Serper credits (100-result queries '
          'cost 2 each)' % (len(qs), len(qs) * 2))

    if a.dry_run:
        for q, dom in qs[:12]:
            print('   %s' % q)
        if len(qs) > 12:
            print('   ... and %d more' % (len(qs) - 12))
        return

    results = []
    if a.from_urls:
        with io.open(a.from_urls, encoding='utf-8') as fh:
            for line in fh:
                u = line.strip()
                if u.startswith('http'):
                    results.append((u, '', ''))
        print('offline: %d urls read from %s' % (len(results), a.from_urls))
    else:
        key = os.environ.get('SERPER_API_KEY', '').strip()
        if not key:
            # every other script here reads .env; this one only read the
            # environment, so a run that looked correct exited having done
            # nothing. Same fallback as verify_emails and owner_discover.
            env = os.path.join(ROOT, '.env')
            if os.path.exists(env):
                for line in io.open(env, encoding='utf-8'):
                    if line.startswith('SERPER_API_KEY='):
                        key = line.split('=', 1)[1].strip()
        if not key:
            sys.exit('SERPER_API_KEY not set. Free tier is 2,500 queries;\n'
                     'sign up at serper.dev, then: export SERPER_API_KEY=...')
        for i, (q, dom) in enumerate(qs, 1):
            try:
                results += serper(q, key)
            except Exception as e:
                print('   query failed: %s (%s)' % (q, type(e).__name__))
            if i % 10 == 0:
                print('   %d/%d queries, %d raw results'
                      % (i, len(qs), len(results)), flush=True)
            time.sleep(0.3)

    known = known_hosts()
    print('known hosts in the master: %d' % len(known))

    seen, rows = set(), []
    kinds = collections.Counter()
    for url, title, snippet in results:
        marker = next((m for m in MARKERS if m in url.lower()), '')
        c = classify(url, marker or 'order.spoton.com')
        if not c:
            kinds['dropped: vendor or aggregator'] += 1
            continue
        kind, h = c
        kinds[kind] += 1
        # An ordering page is one restaurant, so it must be deduped on the
        # URL. Keying on the host would collapse every SkyTab restaurant in
        # the country into a single row, which is how this first ran.
        key = url.split('?')[0].rstrip('/') if kind == 'ordering-page' else h
        if key in seen:
            continue
        seen.add(key)
        # For an ordering page the restaurant's name is in the page title,
        # and their own website still has to be found. For a restaurant site
        # we already have the domain.
        rows.append({'host': h, 'kind': kind, 'url': url,
                     'restaurant': clean_title(title) if kind == 'ordering-page'
                                   else '',
                     'title': (title or '')[:90],
                     'pos_hint': MARKERS.get(marker, ''),
                     'already_known': 'yes' if (kind == 'restaurant-site'
                                                and h in known) else 'no'})

    print()
    for k, n in kinds.most_common():
        print('   %-34s %5d' % (k, n))
    new = [r for r in rows if r['already_known'] == 'no'
           and r['kind'] == 'restaurant-site']
    print()
    print('distinct hosts            : %d' % len(rows))
    print('restaurant sites, NEW     : %d  <- the candidates' % len(new))
    print('restaurant sites, known   : %d'
          % sum(1 for r in rows if r['already_known'] == 'yes'))

    if not rows:
        return
    cols = ['host', 'kind', 'pos_hint', 'restaurant', 'already_known', 'title', 'url']
    with io.open(OUT, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print('\nwrote %s' % OUT)
    print('next: run these hosts through pos_detect + restaurant_email, the '
          'same way osm_new_operators were enriched.')


if __name__ == '__main__':
    main()
