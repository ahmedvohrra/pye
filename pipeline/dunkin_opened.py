"""Which Dunkin' stores from the 'signed, not yet open' table have opened since?

The table comes from the 2026 FDD, so it is months old and some of these stores
are open by now. Copy that says "as you get ready to open" lands badly on an
owner who opened in spring.

Method: pull every Dunkin' OpenStreetMap knows about in each state (matched on
Dunkin's Wikidata ID, Q847743, so it is the brand and not a name that happens to
contain "dunkin"), then look for one at the filed street number in the filed
city.

Read the result honestly:
  opened      OSM has a Dunkin' at that street number in that city. Strong.
  not found   OSM has no match. NOT proof the store is closed or unbuilt: OSM
              lags on new openings. Treat it as "unknown", not "not open".
  no address  the filed line carries no street address. Only a few are TBD; most
              are developer or entity rows (Love's Travel Stops, HARI
              INVESTMENTS INC) that the filing lists without a store address.

Measured 2026-09-13 on 242 rows: 2 confirmed opened (Waldorf MD, Albuquerque NM),
88 not found, 131 no address, 12 OSM query failures. Too thin to drive copy, so
sequence D is written to read true whether or not the store is open.
"""
import csv, json, os, re, sys, time, collections, urllib.request, urllib.parse

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'data', 'fdd', 'dunkin_contactable_leads.csv')
OUT = os.path.join(ROOT, 'data', 'openings', 'dunkin_opened.csv')
API = 'https://overpass-api.de/api/interpreter'


def state_dunkins(st):
    q = ('[out:json][timeout:90];area["ISO3166-2"="US-%s"]->.a;'
         'nwr["brand:wikidata"="Q847743"](area.a);out tags center;' % st)
    for attempt in range(4):
        try:
            req = urllib.request.Request(API, data=urllib.parse.urlencode({'data': q}).encode(),
                                         headers={'User-Agent': 'pye-research/1.0'})
            return json.load(urllib.request.urlopen(req, timeout=120)).get('elements', [])
        except Exception as e:
            time.sleep(15 * (attempt + 1))
    return None


def parse(line):
    # "AL Dora 365472 5960 Flat Top Rd Jagadish Patel ..." -> number, first street word
    m = re.search(r'\b\d{6}\s+(TBD|(\d+)\s+([A-Za-z0-9]+))', line)
    if not m or m.group(1) == 'TBD':
        return None, None
    return m.group(2), m.group(3).lower()


rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
by_state = collections.defaultdict(list)
for r in rows:
    by_state[r['state']].append(r)

res = []
for st in sorted(by_state):
    stores = state_dunkins(st)
    print('%s: %s Dunkin in OSM' % (st, 'query failed' if stores is None else len(stores)), flush=True)
    for r in by_state[st]:
        num, word = parse(r['source_line'])
        city = r['opening_cities'].split(';')[0].split(',')[0].strip().lower()
        status, ev = 'no address', ''
        if num and stores is None:
            status = 'unknown (OSM query failed)'
        elif num:
            status = 'not found'
            for s in stores:
                t = s.get('tags', {})
                hn = (t.get('addr:housenumber') or '').strip()
                street = (t.get('addr:street') or '').lower()
                ocity = (t.get('addr:city') or '').lower()
                # the filed city must match. The first version accepted a house
                # number plus a street-word substring, and a one-letter word like
                # "e" matched "East Basin Road": 9 of its 11 "opened" stores were
                # a different store with the same house number, in another city
                # (Towanda PA matched to Media PA).
                street_words = set(re.findall(r'[a-z0-9]+', street))
                if hn == num and city == ocity and (len(word) > 1 and word in street_words):
                    status = 'opened'
                    ev = '%s %s, %s' % (hn, t.get('addr:street', ''), t.get('addr:city', ''))
                    break
        res.append({'email': r['email'], 'contact_name': r['contact_name'],
                    'opening_cities': r['opening_cities'], 'filed_line': r['source_line'][:80],
                    'status': status, 'evidence': ev})
    time.sleep(3)

with open(OUT, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(res[0].keys()))
    w.writeheader(); w.writerows(res)
print('\n', collections.Counter(x['status'] for x in res).most_common(), '->', OUT)
