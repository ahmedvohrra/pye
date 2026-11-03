"""Download every named food venue in the US from OpenStreetMap, state by state.

Why: our location count only sees 11 metros plus the restaurant's own site, so
a brand with branches elsewhere looks like one store and fails Jegil's 3+ rule.
Querying OSM once per brand works (American Flatbread 6, Capital Ale House 4)
but takes ~50s a query and times out about a third of the time; 1,411 brands
would take ~20 hours. One download per state, then counting locally, is faster
and lets us match on the website domain instead of the name alone.

Resumable: a state whose file already exists is skipped. Rotates between
public Overpass mirrors and backs off on 429/504.

  python osm_us_food.py
"""
import csv, json, os, sys, time, urllib.request, urllib.parse

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'data', 'locations', 'osm_us_food')
MIRRORS = ['https://overpass-api.de/api/interpreter',
           'https://overpass.kumi.systems/api/interpreter',
           'https://overpass.private.coffee/api/interpreter']
STATES = ('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS '
          'MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY').split()
FIELDS = ['state', 'lat', 'lon', 'name', 'brand', 'brand_wikidata', 'amenity', 'website',
          'housenumber', 'street', 'city', 'postcode']


AMENITIES = ['restaurant', 'fast_food', 'cafe', 'bar', 'pub', 'ice_cream']


def _query(q, attempts, label):
    for attempt in range(attempts):
        url = MIRRORS[attempt % len(MIRRORS)]
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({'data': q}).encode(),
                                         headers={'User-Agent': 'pye-research/1.0'})
            data = json.load(urllib.request.urlopen(req, timeout=360))
            if not data.get('elements') and 'remark' in data:
                raise RuntimeError(data['remark'][:120])
            return data.get('elements', [])
        except Exception as e:
            wait = 20 * (attempt + 1)
            print('  %s attempt %d on %s failed: %s; waiting %ds'
                  % (label, attempt + 1, url.split('/')[2], str(e)[:90], wait), flush=True)
            time.sleep(wait)
    return None


def fetch(st):
    """Whole state in one query; if that keeps timing out, one query per type.

    California, Texas, Florida and New York are big enough that the public
    Overpass servers 504 on a single query (CA did on 2026-09-15). Splitting by
    amenity keeps each answer small. A state only counts as done when every
    part came back, so a partial state is never saved as if it were complete.
    """
    area = 'area["ISO3166-2"="US-%s"]->.a;' % st
    q = ('[out:json][timeout:300];' + area +
         'nwr["amenity"~"^(restaurant|fast_food|cafe|bar|pub|ice_cream)$"]["name"](area.a);'
         'out tags center;')
    els = _query(q, 3, st)
    if els is not None:
        return els
    print('  %s: whole-state query failed, splitting by venue type' % st, flush=True)
    merged = {}
    for am in AMENITIES:
        part = _query('[out:json][timeout:300];' + area +
                      'nwr["amenity"="%s"]["name"](area.a);out tags center;' % am, 6, '%s/%s' % (st, am))
        if part is None:
            return None
        for e in part:
            merged[(e.get('type'), e.get('id'))] = e
        print('  %s/%s: %d' % (st, am, len(part)), flush=True)
        time.sleep(4)
    return list(merged.values())


done, failed = 0, []
for st in STATES:
    path = os.path.join(OUT, st + '.csv')
    if os.path.exists(path):
        done += 1
        continue
    t = time.time()
    els = fetch(st)
    if els is None:
        failed.append(st)
        continue
    with open(path + '.tmp', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for e in els:
            g = e.get('tags', {})
            c = e.get('center') or {'lat': e.get('lat', ''), 'lon': e.get('lon', '')}
            w.writerow({'state': st, 'lat': c.get('lat', ''), 'lon': c.get('lon', ''),
                        'name': g.get('name', ''), 'brand': g.get('brand', ''),
                        'brand_wikidata': g.get('brand:wikidata', ''), 'amenity': g.get('amenity', ''),
                        'website': g.get('website') or g.get('contact:website', ''),
                        'housenumber': g.get('addr:housenumber', ''), 'street': g.get('addr:street', ''),
                        'city': g.get('addr:city', ''), 'postcode': g.get('addr:postcode', '')})
    os.replace(path + '.tmp', path)
    done += 1
    print('%s: %6d venues in %4.0fs  (%d/%d states)' % (st, len(els), time.time() - t, done, len(STATES)), flush=True)
    time.sleep(4)

print('\nfinished: %d/%d states; failed: %s' % (done, len(STATES), failed or 'none'), flush=True)
