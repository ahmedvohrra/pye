"""Clean the SkyTab/SpotOn storefront emails into upload candidates.

Input: build/storefronts_emails.csv (storefront_websites.py found a site per
storefront by name, restaurant_email.py scraped an address off it).

The website was matched by name only, so a namesake in another city is
possible, and our SO copy names their POS. A row is kept only when the site
itself backs the match:
  pos      the homepage links to the same ordering platform (or Shift4/SpotOn)
  city     the homepage names the storefront's city
Anything else is dropped. Then it removes addresses we already hold (master,
both storefront files, suppress list, Instantly dump) and checks live HubSpot
by email (read only, batch of 100; nothing is written to HubSpot or to
data/hubspot_activity.csv).

Free. No paid API. Output: build/storefront_candidates.csv, ready for
MillionVerifier (which needs Ahmed's yes) and then the normal merge.

  python pipeline/storefront_leads.py
"""
import concurrent.futures as cf
import csv
import json
import os
import re
import sys
import time
from urllib.parse import urlparse

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import restaurant_email as RE                                # noqa: E402
import hubspot_age as HA                                     # noqa: E402

SRC = os.path.join(ROOT, 'build', 'storefronts_emails.csv')
OUT = os.path.join(ROOT, 'build', 'storefront_candidates.csv')

STATES = {
 'New York': 'NY', 'Los Angeles': 'CA', 'Chicago': 'IL', 'Houston': 'TX', 'Phoenix': 'AZ',
 'Philadelphia': 'PA', 'San Antonio': 'TX', 'San Diego': 'CA', 'Dallas': 'TX', 'Austin': 'TX',
 'Jacksonville': 'FL', 'Fort Worth': 'TX', 'San Jose': 'CA', 'Columbus': 'OH', 'Charlotte': 'NC',
 'Indianapolis': 'IN', 'San Francisco': 'CA', 'Seattle': 'WA', 'Denver': 'CO', 'Oklahoma City': 'OK',
 'Nashville': 'TN', 'Washington': 'DC', 'El Paso': 'TX', 'Las Vegas': 'NV', 'Boston': 'MA',
 'Detroit': 'MI', 'Louisville': 'KY', 'Portland': 'OR', 'Memphis': 'TN', 'Baltimore': 'MD',
 'Milwaukee': 'WI', 'Albuquerque': 'NM', 'Tucson': 'AZ', 'Fresno': 'CA', 'Sacramento': 'CA',
 'Mesa': 'AZ', 'Atlanta': 'GA', 'Kansas City': 'MO', 'Colorado Springs': 'CO', 'Omaha': 'NE',
 'Raleigh': 'NC', 'Miami': 'FL', 'Virginia Beach': 'VA', 'Long Beach': 'CA', 'Oakland': 'CA',
 'Minneapolis': 'MN', 'Tulsa': 'OK', 'Bakersfield': 'CA', 'Tampa': 'FL', 'Arlington': 'TX',
 'Wichita': 'KS', 'Aurora': 'CO', 'New Orleans': 'LA', 'Cleveland': 'OH', 'Honolulu': 'HI',
 'Anaheim': 'CA', 'Henderson': 'NV', 'Orlando': 'FL', 'Lexington': 'KY', 'Stockton': 'CA',
 'Riverside': 'CA', 'Corpus Christi': 'TX', 'Irvine': 'CA', 'Cincinnati': 'OH', 'Santa Ana': 'CA',
 'Newark': 'NJ', 'Saint Paul': 'MN', 'Pittsburgh': 'PA', 'Greensboro': 'NC', 'Durham': 'NC',
 'Lincoln': 'NE', 'Jersey City': 'NJ', 'Plano': 'TX', 'Anchorage': 'AK', 'North Las Vegas': 'NV',
 'St. Louis': 'MO', 'Madison': 'WI', 'Chandler': 'AZ', 'Gilbert': 'AZ', 'Reno': 'NV',
 'Buffalo': 'NY', 'Chula Vista': 'CA', 'Fort Wayne': 'IN', 'Lubbock': 'TX', 'Toledo': 'OH',
 'St. Petersburg': 'FL', 'Laredo': 'TX', 'Irving': 'TX', 'Chesapeake': 'VA', 'Glendale': 'AZ',
 'Winston-Salem': 'NC', 'Scottsdale': 'AZ', 'Garland': 'TX', 'Boise': 'ID', 'Norfolk': 'VA',
 'Spokane': 'WA', 'Richmond': 'VA', 'Fremont': 'CA', 'Huntsville': 'AL', 'Birmingham': 'AL'}

POS_MARK = {'skytab': ('online.skytab.com', 'skytab', 'shift4', 'harbortouch'),
            'spoton': ('order.spoton.com', 'spoton.com', 'spoton')}
JUNK_HOST = ('.top', 'wixpress', 'sentry', 'example.', 'godaddy', 'squarespace', 'domain.com')
JUNK_LOCAL = ('noreply', 'no-reply', 'donotreply', 'privacy', 'abuse', 'webmaster', 'postmaster',
              'support')
VENDOR = {'skytab': 'Shift4 (SkyTab)', 'spoton': 'SpotOn'}


def norm(h):
    return (h or '').lower().split(':')[0].removeprefix('www.')


def held():
    """Every address and business domain we already hold or must not mail."""
    emails, domains = set(), set()
    for f in ('master.csv', 'data/locations/pos_storefront_leads.csv',
              'data/locations/pos_directory_leads.csv', 'data/suppress.csv'):
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p, encoding='utf-8', errors='ignore')):
            e = (r.get('email') or '').strip().lower()
            if e:
                emails.add(e)
            for k in ('website', 'domain'):
                d = norm(urlparse(r.get(k) or '').netloc or r.get(k) or '')
                if d and '.' in d:
                    domains.add(d)
    dump = os.path.join(ROOT, 'build', 'instantly_leads_dump.json')
    if os.path.exists(dump):
        for x in json.load(open(dump, encoding='utf-8')):
            e = (x.get('email') or '').strip().lower() if isinstance(x, dict) else ''
            if e:
                emails.add(e)
    return emails, domains


def check_site(row):
    """Return (match, evidence) from the restaurant's homepage."""
    html = RE.fetch(row['website']) or ''
    low = html.lower()
    key = (urlparse(row['storefront']).path.strip('/').split('/') or [''])[0].lower()
    for mark in POS_MARK.get(row['platform'], ()) + ((key,) if len(key) >= 6 else ()):
        i = low.find(mark)
        if i >= 0:
            return 'pos', re.sub(r'\s+', ' ', html[max(0, i - 40):i + 80])
    city = row['city'].split(',')[0].strip().lower()
    if city and city in low:
        return 'city', city
    return '', ''


def hubspot(emails):
    tok = next((l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env'), encoding='utf-8')
                if l.startswith('HUBSPOT_TOKEN=')), '')
    found = {}
    emails = sorted(emails)
    for i in range(0, len(emails), 100):
        r = None
        for attempt in range(6):
            try:
                r = requests.post('https://api.hubapi.com/crm/v3/objects/contacts/batch/read',
                                  headers={'Authorization': 'Bearer ' + tok}, timeout=60,
                                  json={'idProperty': 'email',
                                        'properties': HA.PROPS,
                                        'inputs': [{'id': e} for e in emails[i:i + 100]]})
            except requests.RequestException:
                r = None
                time.sleep(5 + attempt * 5)
                continue
            if r.status_code != 429:
                break
            time.sleep(5 + attempt * 5)
        if r is None or r.status_code not in (200, 207):
            sys.exit('HubSpot read failed: %s' % r.text[:150])
        for res in r.json().get('results', []):
            p = res['properties']
            dates = [p[k][:10] for k in HA.TOUCH if p.get(k)]
            found[(p.get('email') or '').lower()] = {
                'lifecyclestage': p.get('lifecyclestage') or '',
                'deals': p.get('num_associated_deals') or '0',
                'last_touch': max(dates) if dates else ''}
    return found


def main():
    rows = [r for r in csv.DictReader(open(SRC, encoding='utf-8')) if r.get('rest_email')]
    have_e, have_d = held()
    stats, keep, seen = {}, [], set()

    def drop(why):
        stats[why] = stats.get(why, 0) + 1

    todo = []
    for r in rows:
        e = r['rest_email'].strip().lower()
        local, _, dom = e.partition('@')
        site = norm(urlparse(r['website']).netloc)
        if any(j in dom or j in site for j in JUNK_HOST) or any(j in local for j in JUNK_LOCAL):
            drop('junk address or host')
            continue
        if r['rest_email_grade'] != 'freemail' and norm(dom) != site and not site.endswith('.' + norm(dom)):
            drop('email domain is not the website')
            continue
        if e in have_e or e in seen:
            drop('already held or duplicate')
            continue
        if site in have_d:
            drop('business already held')
            continue
        seen.add(e)
        todo.append(r)

    with cf.ThreadPoolExecutor(12) as ex:
        checks = list(ex.map(check_site, todo))
    for r, (how, ev) in zip(todo, checks):
        if not how:
            drop('site does not show their POS or city')
            continue
        city = r['city'].split(',')[0].strip()
        st = r['city'].split(',')[1].strip() if ',' in r['city'] else STATES.get(city, '')
        keep.append({'email': r['rest_email'].strip().lower(), 'source': r['platform'] + '_google',
                     'restaurant': r['name'], 'city': city, 'state': st, 'website': r['website'],
                     'pos_vendor': VENDOR[r['platform']],
                     'pos_evidence': (r['storefront'] + ' | site: ' + ev)[:300],
                     'site_match': how, 'email_grade': r['rest_email_grade'],
                     'email_source_url': r['website']})

    # Ahmed's rule (2026-11-05), same quiet() as build_master: a HubSpot
    # contact may be mailed only at lead/blank/subscriber, no deal, and no
    # activity for 6 months. Anything else stays blocked.
    hs = hubspot([k['email'] for k in keep]) if keep else {}
    for k in keep:
        h = hs.get(k['email'])
        if not h:
            k['hubspot'] = ''
        else:
            k['hubspot'] = '%s, deals %s, last %s, %s' % (
                h['lifecyclestage'] or 'blank', h['deals'], h['last_touch'],
                'quiet' if HA.quiet(k['email'], {k['email']: h}) else 'BLOCKED')
    ok = [k for k in keep if 'BLOCKED' not in k['hubspot']]
    stats['in HubSpot and live (blocked)'] = len(keep) - len(ok)
    stats['in HubSpot but quiet (kept)'] = sum(1 for k in ok if k['hubspot'])

    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(keep[0].keys()) if keep else ['email'])
        w.writeheader()
        w.writerows(keep)
    print('%d scraped emails' % len(rows))
    for k, v in sorted(stats.items(), key=lambda x: -x[1]):
        print('  dropped/held %-40s %d' % (k, v))
    print('%d candidates, %d mailable (pos match %d, city match %d) -> %s' % (
        len(keep), len(ok), sum(k['site_match'] == 'pos' for k in ok),
        sum(k['site_match'] == 'city' for k in ok), OUT))


if __name__ == '__main__':
    main()
