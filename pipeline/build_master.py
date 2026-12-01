"""Merge every source into one master file: one row per contact, every column.

The problem this solves: contacts were spread across sixty-odd CSVs, each
holding a different slice of what we know. Nobody could answer "what do we know
about this person" or "what is this row still missing" without opening five
files.

master.csv answers both. Every contact appears exactly once. Every enrichment
column exists on every row, blank where that step has not run yet. So a blank is
information: it tells you what to do next, per row.

`mailable` and `blocked_reason` are computed, not stored. A row is mailable only
with an email, a signal and a sequence. Everything else is told, in writing, why
it is not.

Rebuild it any time. It reads the sources and never writes back to them, so
running it twice is safe.

  python build_master.py -o ../master.csv
"""
import argparse
import csv
import os
import sys
import collections
import hashlib
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from location_rules import site_matches_name, trusted_count, clean_evidence
from mail_domains import is_real_business_address, is_consumer, clean_address
import provenance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')

COLUMNS = [
    'email', 'email_type', 'first_name', 'last_name', 'title',
    'restaurant', 'legal_entity',
    'city', 'state', 'metro', 'address', 'website', 'domain',
    'phone', 'phone_source', 'phone_all',
    'name_source', 'name_evidence', 'name_dropped', 'crm_status',
    'not_an_operator',
    'units_site', 'units_site_method', 'units_site_evidence',
    'source', 'segment', 'unit_count',
    'pos_vendor', 'pos_confidence', 'pos_evidence',
    'review_category', 'review_share', 'reviews_read', 'review_evidence',
    'job_signal', 'job_url', 'job_age_days',
    'mx_status', 'verified_status',
    'units_seen', 'units_evidence', 'icp_band',
    'signal', 'sequence', 'mailable', 'blocked_reason', 'not_their_page',
    'note_status', 'note_owner', 'note',
] + provenance.COLUMNS     # last, so no existing column moves

ROLE = {'info', 'contact', 'hello', 'catering', 'events', 'office', 'admin',
        'orders', 'reservations', 'management', 'manager', 'sales', 'general',
        'mail', 'team', 'hi', 'book', 'bookings', 'press', 'media'}


# a "website" that points at a social profile or a marketplace is not the
# restaurant's own site, so counting locations under it would merge unrelated
# businesses into one giant operator
AGGREGATOR = re.compile(
    r'^(facebook|instagram|twitter|yelp|yelp\.to|tripadvisor|linktr|linktree|'
    r'foursquare|opentable|resy|order\.online|doordash|ubereats|grubhub|'
    r'seamless|slicelife|singleplatform|places\.singleplatform|menupages|'
    r'allmenus|zmenu|sites\.google|business\.site|godaddysites|beyondmenu|'
    r'toasttab|order\.toasttab|square\.site|chownow|menufy|clover|spoton|'
    r'popmenu|wixsite|x)\.', re.I)


def is_aggregator(host):
    return bool(AGGREGATOR.match(host or ''))


def host_of(value):
    v = (value or '').strip().lower()
    v = re.sub(r'^[a-z]+://', '', v).split('/')[0].split('?')[0]
    return v[4:] if v.startswith('www.') else v


def blank():
    return {c: '' for c in COLUMNS}


# MillionVerifier verdicts that mean the address must not be mailed. catch_all
# is deliberately absent: it means the domain accepts everything, which is how
# most small restaurants on Google Workspace look, and treating it as bad would
# throw away a third of the list.
VERIFY_BLOCK = {'invalid', 'unknown', 'disposable', 'error'}


def brand_display(raw, overrides):
    """A franchise filing's brand cell, turned into something you can write.

    Filings put the trading name, the franchisor entity and the agreement type
    in one cell, and shout the lot in capitals. The copy says "You signed on for
    a new {restaurant} location", so whatever comes out of here is read by a
    human who knows their own brand's name.
    """
    b = (raw or '').strip()
    if b in overrides:
        return overrides[b]
    b = re.split(r'\s*[;,]\s*|\s+\(', b)[0]          # first trading name only
    b = re.sub(r'\b(LLC|L\.L\.C\.?|INC|CORP|LTD|LP|FRANCHISING|FRANCHISE|'
               r'ENTERPRISES|HOLDINGS)\b\.?', '', b, flags=re.I).strip()
    if b.isupper():
        # Capitals are the filing's house style, not the brand's. Apostrophes
        # must not restart a word: "DUNKIN'" is Dunkin', never Dunkin'S.
        b = re.sub(r"[A-Za-z]+('[A-Za-z]+)?",
                   lambda m: m.group(0)[0].upper() + m.group(0)[1:].lower(), b)
    return re.sub(r'\s{2,}', ' ', b).strip(' -,')


def load(path):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        return []
    return list(csv.DictReader(open(p, encoding='utf-8-sig')))


def add(master, email, source, **fields):
    """Insert or enrich. Never overwrites a value that is already filled."""
    e = clean_address(email)
    if not e or '@' not in e:
        return
    if not is_real_business_address(e):
        return              # a font author's address, picked up out of a CSS file
    r = master.get(e)
    if r is None:
        r = blank()
        r['email'] = e
        r['source'] = source
        r['domain'] = e.split('@')[1]
        r['email_type'] = 'role' if e.split('@')[0] in ROLE else 'person'
        master[e] = r
    for k, v in fields.items():
        if k in r and v and not r[k]:
            r[k] = v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--out', default=os.path.join(ROOT, 'master.csv'))
    a = ap.parse_args()
    m = {}

    # 1. send-ready list: already carries a signal and a sequence
    for r in load('data/sendlists/sendlist.csv'):
        add(m, r.get('email'), 'our_scrape',
            first_name=r.get('first_name'), last_name=r.get('last_name'),
            title=r.get('title'), restaurant=r.get('restaurant'),
            legal_entity=r.get('legal_entity'), city=r.get('city'),
            metro=r.get('metro'), address=r.get('address'),
            website=r.get('website'), phone=r.get('phone'),
            segment=r.get('segment'), unit_count=r.get('unit_count'),
            pos_vendor=r.get('pos_vendor'),
            pos_confidence='high' if r.get('pos_vendor') else '',
            signal=r.get('signal'), sequence=r.get('sequence'))

    # 2. harvested, has an email, no signal yet
    for r in load('data/sendlists/pye_unassigned_cohort.csv'):
        add(m, r.get('email'), 'our_scrape',
            first_name=r.get('first_name'), last_name=r.get('last_name'),
            title=r.get('title'), restaurant=r.get('dba'),
            legal_entity=r.get('company_name'), city=r.get('city'),
            metro=r.get('metro'), address=r.get('address'),
            website=r.get('website'), phone=r.get('phone'),
            segment='independent')

    # 2b. The harvest itself. Sections 1 and 2 read files that were BUILT from
    # data/raw at some point in the past, which means master was reading a
    # snapshot rather than the source. 328 addresses sat in data/raw and had
    # never reached master, 149 of them with a POS already detected and so
    # immediately sendable. Anything that lands in the raw files from here on --
    # a re-scan, a second email pass -- now arrives here directly.
    #
    # Two address columns, and they are different things. `email` comes from the
    # city licence record and belongs to the owner. `rest_email` was read off
    # the restaurant's own website. Both are real contacts, so both go in.
    for fn in sorted(os.listdir(os.path.join(ROOT, 'data', 'raw'))):
        if not fn.endswith('_pos.csv'):
            continue
        for r in load(os.path.join('data', 'raw', fn)):
            for col in ('email', 'rest_email'):
                add(m, r.get(col), 'our_scrape',
                    **provenance.carry(r, 'rest_' if col == 'rest_email' else ''),
                    first_name=r.get('first_name'), last_name=r.get('last_name'),
                    title=r.get('title'), restaurant=r.get('dba'),
                    legal_entity=r.get('company_name'), city=r.get('city'),
                    address=r.get('address'), website=r.get('website'),
                    phone=r.get('phone'), segment='independent',
                    unit_count=r.get('unit_count'),
                    # metro_from_osm.py writes a state column; the older
                    # harvests have none, so this is a no-op on those.
                    state=r.get('state'),
                    pos_vendor=r.get('pos_vendor'),
                    pos_confidence=r.get('pos_confidence'),
                    # The harvest records the string it matched on, and this
                    # used to drop it. Every POS row that came from a metro
                    # carried a vendor with nothing to check it against, while
                    # the COLUMN GUIDE told the reader to check pos_evidence
                    # before trusting the vendor. 19 of the 27 Shift4 rows were
                    # unverifiable for exactly this reason.
                    pos_evidence=(r.get('pos_evidence') or '')[:200])

    # 3. Littrell contacts, already filtered to fresh + restaurant
    # littrell_contacts_all.csv (littrell_clean.py, 2026-09-16) replaces the
    # hand-filtered batch-1 file: all three sheets, one rule set.
    for r in load('data/littrell/littrell_contacts_all.csv'):
        add(m, r.get('email'), 'littrell',
            first_name=r.get('first_name'), last_name=r.get('last_name'),
            title=r.get('title'), restaurant=r.get('dba'),
            legal_entity=r.get('company_name'), city=r.get('city'),
            state=r.get('state'), metro=r.get('metro'),
            address=r.get('address'), website=r.get('website'),
            phone=r.get('phone'), segment='independent')

    # 3b. Operators discovered in the nationwide OpenStreetMap download
    # (osm_discover.py -> enrich_new_operators.py). Each has 3-15 stores
    # sharing one website and was not in our list. Only rows where the site
    # published an address are added; nothing is guessed.
    for r in load('data/locations/osm_new_operators_enriched.csv'):
        if not r.get('email'):
            continue
        # The state is the one this operator has most stores in. The city
        # must therefore be a city IN that state, and it used to be simply
        # the first address in the evidence list, which is not sorted the
        # same way. 314 of 2,009 operators (16%) got a city from the wrong
        # state: Sweetwaters Coffee, a Michigan operator with one store in
        # Arizona, read as Scottsdale, MI. Sequence H writes the city into
        # the email -- "in Scottsdale and a few more" -- so this was a
        # wrong fact in live copy, not just an untidy column.
        first_state = (r.get('states') or '').split(':')[0].strip()
        first_city = ''
        for ev in (r.get('evidence') or '').split('|'):
            town, _, tail = ev.strip().rpartition(',')
            bits = tail.split()
            if town and town != '?' and bits and bits[0] == first_state:
                first_city = town.strip()
                break
        add(m, r['email'], 'osm_discovery', **provenance.carry(r),
            restaurant=r.get('name'), website=r.get('website'),
            city='' if first_city == '?' else first_city, state=first_state,
            segment='multi-location', unit_count=r.get('units_osm'),
            units_seen=r.get('units_osm'),
            units_evidence=('osm (discovery): ' + (r.get('evidence') or ''))[:300],
            pos_vendor=r.get('pos_vendor'), pos_confidence=r.get('pos_confidence'),
            pos_evidence=(r.get('pos_evidence') or '')[:200])

    # 3c. Named owners at those same OSM operators, from Apify Leads Finder
    # (apify_leads_finder.py, 2026-11-07). 92% of the operators publish only a
    # contact form, so 3b reaches few of them. One best contact per operator
    # (owner > founder > c_suite > partner > vp > director), only where the
    # contact's own company domain is the operator's website, so the store
    # count belongs to them. Management companies with a different domain
    # were dropped: we cannot say which stores they run.
    for r in load('data/locations/leads_finder_contacts.csv'):
        first_state = (r.get('states') or '').split(':')[0].strip()
        first_city = ''
        for ev in (r.get('evidence') or '').split('|'):
            town, _, tail = ev.strip().rpartition(',')
            bits = tail.split()
            if town and town != '?' and bits and bits[0] == first_state:
                first_city = town.strip()
                break
        add(m, r['email'], 'leads_finder', **provenance.carry(r),
            first_name=r.get('first_name'), last_name=r.get('last_name'),
            title=r.get('title'), restaurant=r.get('name'),
            website=r.get('website'), city=first_city, state=first_state,
            segment='multi-location', unit_count=r.get('units_osm'),
            units_seen=r.get('units_osm'),
            units_evidence=('osm (discovery): ' + (r.get('evidence') or ''))[:300],
            pos_vendor=r.get('pos_vendor'), pos_confidence=r.get('pos_confidence'),
            pos_evidence=(r.get('pos_evidence') or '')[:200])

    # 3d. Operators found in state liquor licence open data (NY SLA, TX TABC,
    # Colorado), 2026-11-09. Licences were grouped into operators by trade
    # name, legal owner and (Texas) mailing address; a group needed 3+
    # premises and a shared owner or mailing address, or the brand inside the
    # owner LLC names. Website from a domain guess checked against the page,
    # or OSM's website tag for a venue of the same name in the same city;
    # email published on that site. Chains and non-restaurants removed by
    # hand. Group files: data/licences/.
    for r in load('data/locations/liquor_licence_operators.csv'):
        add(m, r['email'], 'liquor_licence', **provenance.carry(r),
            restaurant=r.get('name'), website=r.get('website'),
            city=r.get('city'), state=r.get('state'),
            segment='multi-location', unit_count=r.get('units'),
            units_seen=r.get('units'),
            units_evidence=(r.get('units_evidence') or '')[:300],
            legal_entity=(r.get('licence_owners') or '').split(' | ')[0],
            # The scan kept the vendor but not its confidence, and some of
            # these vendors are ordering marketplaces. Left blank so a
            # DoorDash link cannot become "we can see their POS".
            pos_vendor=r.get('pos_vendor'),
            pos_evidence=(r.get('pos_evidence') or '')[:200])

    # 3e. San Diego County food facility permits (Socrata r2v4-ba3x),
    # 2026-11-12. Every permit names its owner and carries the owner's own
    # email, so no website guessing. Grouped by owner email and owner name;
    # 3-20 active restaurant permits; chains, fuel, grocers, institutions and
    # corporate licensing inboxes removed. Live HubSpot checked, verified.
    for r in load('data/locations/sd_permit_operators.csv'):
        add(m, r['email'], 'sd_permits',
            restaurant=r.get('name'), website=r.get('website'),
            city=r.get('city'), state=r.get('state'),
            segment='multi-location', unit_count=r.get('units'),
            units_seen=r.get('units'),
            units_evidence=(r.get('units_evidence') or '')[:300],
            legal_entity=(r.get('licence_owners') or '').split(' | ')[0])

    # 3f. Prospeo free-trial owners (2026-11-25). Person database, so the
    # unit count is NOT Prospeo's headcount: each row's units and evidence
    # were checked by hand against the operator's own site or press, and
    # only rows with 3+ proven locations and a MillionVerifier ok are here.
    for r in load('data/locations/prospeo_leads.csv'):
        add(m, r['email'], 'prospeo',
            first_name=r.get('first_name'), last_name=r.get('last_name'),
            title='Owner', restaurant=r.get('restaurant'),
            website=r.get('website'), city=r.get('city'), state=r.get('state'),
            segment='multi-location', unit_count=r.get('units'),
            units_seen=r.get('units'),
            units_evidence=(r.get('units_evidence') or '')[:300])

    # 4. POS detection is per domain, so it applies to every row on that domain
    pos = {}
    for r in load('data/littrell/littrell_pos.csv'):
        if r.get('pos_vendor'):
            pos[r['domain']] = (r['pos_vendor'], r.get('pos_confidence', ''))
    for r in m.values():
        if r['domain'] in pos and not r['pos_vendor']:
            r['pos_vendor'], r['pos_confidence'] = pos[r['domain']]
            if r['pos_confidence'] == 'high' and not r['sequence']:
                r['signal'] = 'POS detected: ' + r['pos_vendor']
                r['sequence'] = 'E - we can see their POS'

    # 4a1. Littrell's POS file stores no evidence, so every label in it was
    # unverifiable. littrell_pos_verified.csv re-reads those sites and keeps the
    # matched link. 172 of 185 agreed. A re-scan that found nothing is treated
    # as a site that would not load, not as a correction: the old label stays,
    # without evidence.
    #
    # This is also what rescued Olo. Its old detections matched Wix's internal
    # flags, but the re-scan shows real Olo subdomains (raffertys.olo.com,
    # kerbeylanecafe.olo.com), so Olo counts again where the evidence says so.
    verified = {}
    for r in load('data/locations/littrell_pos_verified.csv'):
        h = host_of(r.get('website'))
        if h and r.get('pos_vendor'):
            verified[h] = r
    for r in m.values():
        v = verified.get(host_of(r.get('website')))
        if v:
            r['pos_vendor'] = v['pos_vendor']
            r['pos_confidence'] = v.get('pos_confidence', '')
            r['pos_evidence'] = (v.get('pos_evidence') or '')[:200]

    # 4a0. Sites that had never been through POS detection at all: Littrell
    # rows and anything added after the metro harvests. pos_extra.csv is that
    # scan, and like every other pass it carries the matched link as evidence.
    #
    # pos_rescan.csv joined the list on 2026-09-27. It re-reads every site
    # that still shows no vendor, with a longer timeout and the ordering
    # subpages, after a 200-site sample measured that a sixth of our
    # no-vendor sites do publish a POS we simply had not looked hard enough
    # for: 10% answered once the 5-second timeout was lifted, 6% keep the
    # ordering link on /order or /menu rather than the homepage.
    for r in (load('data/locations/pos_extra.csv')
              + load('data/locations/pos_extra2.csv')
              + load('data/locations/pos_extra3.csv')
              + load('data/locations/pos_rescan.csv')):
        h = host_of(r.get('website'))
        if not h or not r.get('pos_vendor'):
            continue
        for row in m.values():
            if host_of(row.get('website')) == h and not row['pos_vendor']:
                row['pos_vendor'] = r['pos_vendor']
                row['pos_confidence'] = r.get('pos_confidence', '')
                row['pos_evidence'] = (r.get('pos_evidence') or '')[:200]

    # 4a2. A POS is a trigger no matter which pass found it (fixed 2026-09-16).
    # Section 4 only wrote sequence E for domains in Littrell's POS file, so
    # rows carrying a high-confidence POS from our own harvest (73 Toast, 33
    # Square when this was found) sat with no sequence at all. Directory pages
    # are cleaned up later in 6b, so a POS read off someone else's site does
    # not survive this.
    for r in m.values():
        if r['pos_vendor'] and r['pos_confidence'] == 'high' and not r['sequence']:
            r['signal'] = 'POS detected: ' + r['pos_vendor']
            r['sequence'] = 'E - we can see their POS'

    # 4b/4c. What the restaurant's own site says about how it takes orders,
    # for rows where we could not read a POS.
    #
    # Two buckets, and the order between them is a copy decision:
    #
    #   own ordering   ChowNow, BentoBox, Popmenu, Olo. They pay monthly for it.
    #   marketplace    DoorDash, UberEats, Grubhub, Slice. Commission per order.
    #
    # A restaurant can be on both, and many are. When it is, own ordering wins,
    # because it is the more distinctive fact. Almost everyone is on DoorDash;
    # far fewer pay ChowNow $249 a month, and naming the thing they chose reads
    # as having looked, where naming DoorDash reads as having guessed.
    #
    # Olo is deliberately NOT in the own-ordering list, for two reasons. It used
    # to produce 137 rows, every one a Wix site -- Wix names its own ordering
    # feature OLO internally and the old pattern was matching config, not a
    # link. And a genuine Olo customer is a national brand at Shake Shack scale,
    # which is outside the 3-15 location band entirely. A real Olo row is a row
    # we should not be writing to, so it gets no sequence rather than a wrong
    # one.
    #
    # SpotHopper, Incentivio, OrderExperience, Open Dining and WebOrder were
    # added on 2026-09-28. They are the same kind of thing as ChowNow -- a
    # product the restaurant pays for monthly -- but they were detected by
    # pos_detect and never added here, so 113 rows carried a paid ordering
    # vendor and got no sequence at all. None of them is send-ready today
    # (every one reads as a single location, so Jegil's rule excludes them
    # anyway), but the location count is a floor that rises every time we
    # harvest another metro, and they would have stayed silently unsequenced.
    #
    # Paytronix and MenuFy are left out on purpose. Paytronix sells to chains
    # at Olo's scale, so a genuine row is outside the band. MenuFy charges per
    # order on its common plans, which makes it a marketplace argument, not an
    # "you already pay for this" one.
    # SpotHopper removed 2026-10-13. Every one of its six send-ready rows was
    # detected from a Google Analytics linker config:
    #   gtag('set','linker',{'domains':['tmt.spotapps.co','spothopperapp.com'
    # That proves they use SpotHopper to BUILD THE SITE, not to take orders.
    # SpotHopper is a marketing and website product, so "takes online orders
    # through SpotHopper" is a claim their own site does not support. It is
    # the same mistake as the Wix-flagged Olo rows, which is why Olo now needs
    # a real olo.com link before it counts.
    OWN_ORDERING = ('ChowNow', 'BentoBox', 'Popmenu',
                    'Incentivio', 'OrderExperience', 'Open Dining', 'WebOrder')
    MARKETPLACES = ('DoorDash', 'UberEats', 'Grubhub', 'Slice')
    vendors = {}
    for fn in sorted(os.listdir(os.path.join(ROOT, 'data', 'raw'))):
        if not fn.endswith('_pos.csv'):
            continue
        for r in load(os.path.join('data', 'raw', fn)):
            e = (r.get('rest_email') or '').strip().lower()
            if not e:
                continue
            # pos_all lists every vendor on the page; pos_vendor is only the one
            # we picked. Older files predate pos_all, so fall back to it.
            found = (r.get('pos_all') or r.get('pos_vendor') or '').split('|')
            vendors.setdefault(e, set()).update(v for v in found if v)

    for e, found in vendors.items():
        row = m.get(e)
        if not row or row['sequence']:
            continue
        own = [v for v in OWN_ORDERING if v in found]
        mkt = [v for v in MARKETPLACES if v in found]
        if own:
            row['pos_vendor'] = row['pos_vendor'] or own[0]
            row['pos_confidence'] = row['pos_confidence'] or 'ordering software'
            row['signal'] = 'pays for their own ordering: ' + own[0]
            row['sequence'] = 'G - they pay for their own ordering'
        elif mkt:
            # Sequence F RETIRED 2026-10-13. The marketplace is still recorded,
            # it just no longer earns an email. Its opening line was "You take
            # orders through DoorDash at X", and 70 of its 74 leads were
            # DoorDash: a thing nearly every US restaurant does, so it reads as
            # a guess rather than something we found out. We also checked
            # whether these rows had a real POS hiding behind the marketplace,
            # which would have moved them to E, the strongest sequence. None of
            # the 74 did. With no second signal and a first one worth nothing,
            # there is no email to write.
            row['pos_vendor'] = row['pos_vendor'] or mkt[0]
            row['pos_confidence'] = row['pos_confidence'] or 'marketplace'
            row['signal'] = 'takes orders via ' + mkt[0]
            row['not_their_page'] = ('marketplace only; sequence F retired '
                                     '2026-10-13')

    # 4c2. Same fix as 4a2, for the other two triggers (2026-09-16). F and G
    # were only written while reading our own raw harvest, so 37 rows with a
    # marketplace POS and 77 with ordering software, mostly Littrell's, had no
    # sequence. Olo is deliberately excluded: its detections were Wix sites
    # once before, and the rows carrying it came from a file that stored no
    # evidence, so it is not re-triggered until a fresh scan proves it.
    MKT2 = {'DoorDash', 'UberEats', 'Grubhub', 'Slice'}
    ORD2 = set(OWN_ORDERING)
    # Olo only where the evidence shows a real olo.com link, never from the
    # unverified label alone.

    for r in m.values():
        if r['sequence'] or not r['pos_vendor']:
            continue
        if r['pos_vendor'] in MKT2:
            # See the note above: F is retired, the signal is kept.
            r['signal'] = 'takes orders via ' + r['pos_vendor']
            r['not_their_page'] = ('marketplace only; sequence F retired '
                                   '2026-10-13')
        elif r['pos_vendor'] in ORD2 or (r['pos_vendor'] == 'Olo'
                                        and 'olo.com' in (r.get('pos_evidence') or '')):
            r['signal'] = 'online ordering: ' + r['pos_vendor']
            r['sequence'] = 'G - they pay for their own ordering'

    # 4d. How many locations this operator runs, counted from our own harvest.
    #
    # Jegil's written ICP asks for 3-15 locations, and `unit_count` is empty on
    # almost every row, so nobody could tell whether the list matched. We can
    # count it for free: every venue we harvested carries its website, and a
    # three-location operator appears three times under one domain. Chicago
    # alone: dollop.coffee 10, smallcheval.com 8, theproteinbar.com 7.
    #
    # This is a FLOOR, not a count, and the column name says so. We harvested 11
    # metros. An operator with five stores, three of them in Chicago, reads as
    # three here. It can never overstate, only understate, which is the safe
    # direction: a row that already clears 3 really does clear 3.
    sites = collections.Counter()
    for fn in sorted(os.listdir(os.path.join(ROOT, 'data', 'raw'))):
        if not fn.endswith('_pos.csv'):
            continue
        for r in load(os.path.join('data', 'raw', fn)):
            d = host_of(r.get('website'))
            if d and not is_aggregator(d) and not is_consumer(d):
                sites[d] += 1
    for row in m.values():
        # only the restaurant's own website can carry this. Falling back to the
        # email domain made every contact at gmail.com look like one operator
        # with seven branches.
        d = host_of(row.get('website'))
        n = 0 if not d or is_consumer(d) else sites.get(d, 0)
        if n:
            row['units_seen'] = str(n)
            row['icp_band'] = ('3-15 locations' if 3 <= n <= 15
                               else 'over 15' if n > 15 else 'under 3')

    # 4e. Two passes written for Jegil's rule (2026-09-13).
    #
    # site_units.csv counts locations off each restaurant's own site, with the
    # addresses kept as evidence. It can lift units_seen, never lower it: the
    # metro count is a floor, and a site that lists nothing we could parse is
    # not proof of one location.
    #
    # shift4_hits.csv is a re-read of sites with no real POS, looking for the
    # Shift4 family and SpotOn, the only POS Jegil accepts at a single location.
    site_units = {}
    for r in load('data/locations/site_units.csv'):
        try:
            site_units[host_of(r.get('website'))] = (int(r['units_site']), r.get('address_evidence', ''))
        except (TypeError, ValueError, KeyError):
            pass
    shift4 = {host_of(r.get('website')): r for r in load('data/locations/shift4_hits.csv')}
    for row in m.values():
        h = host_of(row.get('website'))
        if h in site_units:
            n, ev = site_units[h]
            # location_rules: drop phone/unit-number "addresses", and ignore
            # the count entirely when the site belongs to a different name
            # (Dog House Grill -> firestonegrill.com). Audit 2026-09-14.
            if not site_matches_name(row.get('restaurant'), row.get('website'), row.get('domain')):
                row['units_evidence'] = 'ignored: site name does not match restaurant (%s)' % h
                n = 0
            else:
                n = trusted_count(n, ev) or 0
                ev = ' | '.join(clean_evidence(ev))
            try:
                cur = int(row.get('units_seen') or 0)
            except ValueError:
                cur = 0
            if n > cur:
                row['units_seen'] = str(n)
                row['units_evidence'] = ev[:300]
                row['icp_band'] = ('3-15 locations' if 3 <= n <= 15
                                   else 'over 15' if n > 15 else 'under 3')
        if h in shift4 and row.get('pos_confidence') != 'high':
            hit = shift4[h]
            row['pos_vendor'] = hit['pos_vendor']
            row['pos_confidence'] = 'high'
            if not row['sequence'] or row['sequence'][:1] in ('F', 'G'):
                row['signal'] = 'POS detected: ' + hit['pos_vendor']
                row['sequence'] = 'E - we can see their POS'

    # 4f. Fields a send tool needs that the harvest left blank (2026-09-13).
    #
    # State: Instantly schedules by the recipient's time zone, and only 16% of
    # send-ready rows carried one. Every metro we harvested sits in one known
    # state, so a row's city settles it. Birmingham is deliberately absent:
    # there are three (England, Alabama, Michigan) and geo_filter decides it.
    # Dunkin' franchisee rows take the state straight from the filing.
    CITY_STATE = {
        'new york': 'NY', 'brooklyn': 'NY', 'queens': 'NY', 'bronx': 'NY',
        'staten island': 'NY', 'chicago': 'IL', 'los angeles': 'CA',
        'san francisco': 'CA', 'san diego': 'CA', 'san jose': 'CA',
        'oakland': 'CA', 'sacramento': 'CA', 'fresno': 'CA',
        'long beach': 'CA',
        # The Vegas valley, added 2026-09-27 on Jegil's request. The Strip is
        # not in Las Vegas -- it is in Paradise and Winchester, unincorporated
        # Clark County -- so the townships are listed alongside the cities.
        'las vegas': 'NV', 'north las vegas': 'NV', 'henderson': 'NV',
        'paradise': 'NV', 'winchester': 'NV', 'spring valley': 'NV',
        'enterprise': 'NV', 'summerlin': 'NV', 'boulder city': 'NV',
    }
    dunkin = {r['email'].strip().lower(): r
              for r in load('data/fdd/dunkin_contactable_leads.csv') if r.get('email')}
    for row in m.values():
        if not row['state']:
            d = dunkin.get(row['email'])
            if d and d.get('state'):
                row['state'] = d['state']
            else:
                city = (row.get('city') or '').strip().lower()
                st = CITY_STATE.get(city)
                # Birmingham exists in three countries' worth of places, so the
                # city alone is never enough; a 205 or 659 phone is Alabama.
                phone = ''.join(ch for ch in (row.get('phone') or '') if ch.isdigit())
                if city == 'birmingham' and phone.lstrip('1')[:3] in ('205', '659'):
                    st = 'AL'
                if st:
                    row['state'] = st
        # a franchisee named in "signed, not yet open" is the owner by definition
        if row['sequence'].startswith('D') and not row['title']:
            row['title'] = 'Franchise owner'

    # 4g0. Repair FDD addresses whose last letter was cut off by a line wrap.
    # check_mx.py only lists a repair when the short domain is dead and the
    # full one receives mail, so this never rewrites a working address.
    for rep in load('data/mx/repairs.csv'):
        bad, good = rep['bad_domain'], rep['good_domain']
        for e in [e for e, row in m.items() if row['domain'] == bad]:
            row = m.pop(e)
            fixed = e[:-len(bad)] + good
            row['email'], row['domain'] = fixed, good
            m.setdefault(fixed, row)

    # 4g. MX results, where check_mx.py has run. A dead domain blocks the row.
    for r in load('data/mx/mx_status.csv'):
        dom = (r.get('domain') or '').lower()
        for row in m.values():
            if row['domain'] == dom and not row['mx_status']:
                row['mx_status'] = r.get('mx_status', '')

    # 4e2. Nationwide location count from OpenStreetMap (osm_units.py).
    # Our metro count only sees 11 cities and the site count only sees what a
    # site lists, so a brand with branches elsewhere looked like one store.
    # Same rule as the site count: it can lift units_seen, never lower it, and
    # the stores it found are kept as evidence.
    for r in load('data/locations/osm_units.csv'):
        h = host_of(r.get('website'))
        try:
            n = int(r.get('units_osm') or 0)
        except ValueError:
            continue
        for row in m.values():
            if host_of(row.get('website')) != h:
                continue
            try:
                cur = int(row.get('units_seen') or 0)
            except ValueError:
                cur = 0
            if n > cur:
                row['units_seen'] = str(n)
                row['units_evidence'] = ('osm (%s): %s' % (r.get('method', ''), r.get('evidence', '')))[:300]
                row['icp_band'] = ('3-15 locations' if 3 <= n <= 15
                                   else 'over 15' if n > 15 else 'under 3')

    # 4h. Sequence H: several locations, POS not visible (2026-09-16).
    # Jegil's rule passes any POS at 3+ locations, so a 3+ operator is a lead
    # even when its site shows no ordering link. The copy for H never names a
    # POS. Runs after every location count has been applied.
    for row in m.values():
        if row['sequence']:
            continue
        try:
            n = int(row.get('units_seen') or 0)
        except ValueError:
            n = 0
        if n >= 3:
            row['signal'] = 'runs %d locations' % n
            row['sequence'] = 'H - they run several locations'

    # 3d. Franchisee contacts from every FDD worth extracting (2026-09-26).
    #
    # The screener graded all 368 brands; 70 scored A or B, meaning their Item
    # 20 exhibits carry real addresses. Extracting those produced 1,788 new
    # addresses, but 1,162 of them were not restaurants at all: the "food brand
    # universe" file had never been filtered, and Keller Williams Realty alone
    # accounted for 754. data/fdd/non_restaurant_brands.csv names the twelve
    # brands dropped, and why, so the judgement is reviewable rather than
    # buried in a regex.
    #
    # 'ceased' and 'operating' are left out upstream by build_leads: someone who
    # has left the business is not a prospect, and the operating table is the
    # least contactable of the five.
    # A brand name out of a filing is not a name you can put in a sentence.
    # "LONG JOHN SILVER'S SEAFOOD SHOPS LONG JOHN SILVER'S, LLC; LONG JOHN
    # SILVER'S;" is one cell, and "You signed on for a new <that> location" is
    # what preflight caught. data/fdd/brand_names.csv fixes the ones no rule
    # could; brand_display handles the rest.
    overrides = {r['raw']: r['display']
                 for r in load('data/fdd/brand_names.csv') if r.get('display')}

    # How old is the filing this lead came out of? (2026-09-30)
    #
    # Sequence D says "You signed on for a new <brand> location", which is only
    # true while the store is still unopened. A filing lists signings as at its
    # own date, so the claim ages: 289 of our 321 D rows came from 2026 filings
    # and are current, but 28 came from 2024 ones. Two years is long enough for
    # most of those to have opened, and we cannot tell which, so they are
    # blocked rather than mailed a claim we can no longer stand behind.
    #
    # fdd_all_leads.csv carries no year of its own, so it is joined on the
    # brand against the screen file, which does.
    FDD_OLDEST = 2025
    fdd_year = {}
    for r in load('data/fdd/fdd_brand_screen.csv'):
        b = (r.get('brand') or '').strip().upper()
        y = (r.get('fdd_year') or '').strip()
        if b and y.isdigit():
            fdd_year[b] = int(y)

    for r in load('data/fdd/fdd_all_leads.csv'):
        if not (r.get('email') or '').strip():
            continue
        y = fdd_year.get((r.get('brand') or '').strip().upper())
        stale = ''
        if y and y < FDD_OLDEST:
            stale = ('filing from %d, too old to claim they have not opened yet' % y)
        add(m, r['email'], 'fdd', **provenance.carry(r),
            first_name=r.get('first_name'), last_name=r.get('last_name'),
            restaurant=brand_display(r.get('brand'), overrides),
            state=r.get('state'),
            phone=r.get('phone'), segment='franchisee',
            signal=r.get('kind'), sequence=r.get('sequence'),
            not_their_page=stale)

    # NOTE ON ORDER: this must stay ABOVE the verified.csv load below.
    # It sat under it at first, so when verification was read these rows
    # did not exist in `m` yet, `e in m` was False for all 68, and every
    # one silently kept verified_status empty while data/verified.csv
    # held a real verdict for it.
    # Restaurants found by the POS they run, rather than by being on a list.
    #
    # Every other source starts from a list of restaurants and reads the POS
    # off each site, which can only ever find POS customers who were already
    # on a list. That is why we held 1,809 rows on Toast and Square and 72 on
    # SpotOn and SkyTab: the big vendors dominate any list.
    #
    # pos_directory.py runs it backwards. A restaurant on SpotOn links to
    # order.spoton.com from its own site, so searching for that link finds
    # restaurants nobody handed us. name_to_site.py then resolves the name to
    # a website, accepting a candidate ONLY if that site carries the same
    # marker, which is what stops a namesake in another state being mailed a
    # claim about a POS they do not run.
    #
    # It matters for these two vendors because Jegil accepts Shift4 and
    # SpotOn at any size, so every row here qualifies on the POS alone and
    # needs no location count.
    pd_n = 0
    for r in load('data/locations/pos_directory_leads.csv'):
        if not (r.get('email') or '').strip():
            continue
        add(m, r['email'], 'pos_directory', **provenance.carry(r),
            restaurant=r.get('restaurant'),
            website=r.get('website'),
            pos_vendor=r.get('pos_vendor'),
            pos_evidence=r.get('pos_evidence'),
            pos_confidence='high',
            segment='independent',
            signal='online ordering: %s' % (r.get('pos_vendor') or ''),
            sequence='SO - found by their POS')
        pd_n += 1
    if pd_n:
        print('   %d added: found by searching their POS directory' % pd_n)

    # Same idea, bigger net (2026-11-12). Every SkyTab and SpotOn online
    # storefront the Wayback Machine ever captured (online.skytab.com resolved
    # through its public store API, order.spoton.com slugs carry name, city
    # and state), plus a homepage scan of 77k single-site OSM restaurant
    # sites for an anchored order.spoton.com / online.skytab.com /
    # onlineordering.rmpos.com link. Site found from OSM or a domain guess
    # checked against the page; rows whose site now shows another POS were
    # dropped. Live HubSpot checked, verified before merging (Ahmed approved).
    ps_n = 0
    for r in load('data/locations/pos_storefront_leads.csv'):
        if not (r.get('email') or '').strip():
            continue
        add(m, r['email'], 'pos_storefront',
            restaurant=r.get('restaurant'), website=r.get('website'),
            city=r.get('city'), state=r.get('state'),
            pos_vendor=r.get('pos_vendor'),
            pos_evidence=(r.get('pos_evidence') or '')[:200],
            pos_confidence='high',
            segment='independent',
            signal='online ordering: %s' % (r.get('pos_vendor') or ''),
            sequence='SO - found by their POS')
        ps_n += 1
    if ps_n:
        print('   %d added: Shift4/SpotOn storefronts and OSM POS sweep' % ps_n)


    # 4j. MillionVerifier results (2026-09-26). Verifying 1,369 addresses found
    # 81 that do not exist and 52 the server would not answer for. Deleting
    # those rows by hand would work once; the next rebuild would bring them
    # back. They are blocked here instead, so the verdict survives every
    # rebuild and the reason is visible on the row.
    #
    # catch_all is deliberately left sendable. It means the domain accepts
    # everything, which is how most small restaurants on Google Workspace look,
    # and treating it as invalid would throw away a third of the list.
    # verified_status was declared in the columns on day one and never filled;
    # this is what fills it. blocked_reason is computed further down, so the
    # verdict is written onto the row and the reason is derived there, not here.
    for r in load('data/verified.csv'):
        e = (r.get('email') or '').strip().lower()
        res = (r.get('result') or '').strip().lower()
        if e in m and res:
            m[e]['verified_status'] = res

    # 4l. Phone numbers read off the restaurant's own site (phone_scan.py,
    # 2026-10-03). Jegil is in the US and can dial; Ahmed is in Pakistan and
    # cannot, so a number on the row is worth something to him that it is not
    # worth to us, and he asked for them directly.
    #
    # We held 364 of 1,432. The hole was osm_discovery at a flat zero: OSM
    # carries a phone tag and our state extracts never kept the column. Reading
    # the sites was cheaper than re-cutting the nationwide file, and 757 sites
    # returned 444 numbers.
    #
    # Only fills a blank. A number that came with the source row was given to
    # us by whoever compiled it and is not improved by a scrape.
    #
    # phone_all keeps every number the site published, because on a multi-unit
    # operator that list IS the location list: izzos.com prints twelve, all
    # Louisiana area codes. It corroborates units_seen from a second direction,
    # which matters on H, the segment Jegil said he did not trust.
    by_host = collections.defaultdict(list)
    for row in m.values():
        h = host_of(row.get('website'))
        if h:
            by_host[h].append(row)
    for r in load('data/locations/site_phones.csv'):
        if not r.get('phone'):
            continue
        for row in by_host.get(host_of(r.get('website')), ()):
            if not (row.get('phone') or '').strip():
                row['phone'] = r['phone']
                row['phone_source'] = 'their site (%s)' % r.get('method', '')
                row['phone_all'] = (r.get('all_phones') or '')[:300]

    # 4m. The owner's name, read off their own About or Team page
    # (name_scan.py, 2026-10-06). 860 of 1,432 send-ready rows carry no human
    # at all, which is the ceiling on everything that needs a person: a paid
    # phone lookup takes first name, last name and company, and there is no
    # provider that will find "whoever owns this taqueria".
    #
    # 746 sites read, 92 names found, 12%. Most restaurant sites simply never
    # name the owner.
    #
    # name_scan.plausible() is applied again here rather than trusted from the
    # CSV, because the file predates two rounds of filters. The first run
    # returned "Conn Proprietor" (a surname glued to a job title), "Peruvian
    # Brothers" (the restaurant, not the person), "Bill Clinton", "Log In" and
    # a line of lorem ipsum. A wrong name is worse than a blank one: it goes
    # into the greeting the prospect reads AND into a paid lookup.
    import name_scan as _ns
    by_site = {}
    for r in load('data/locations/site_names.csv'):
        if r.get('outcome') != 'found':
            continue
        if not _ns.plausible('%s %s' % (r.get('first_name'), r.get('last_name'))):
            continue
        h = host_of(r.get('website'))
        if h:
            by_site[h] = r
    for row in m.values():
        if (row.get('first_name') or '').strip():
            continue
        r = by_site.get(host_of(row.get('website')))
        if r:
            row['first_name'] = r['first_name']
            row['last_name'] = r['last_name']
            row['title'] = row.get('title') or r.get('role', '')
            row['name_source'] = 'their site (%s)' % r.get('method', '')
            row['name_evidence'] = (r.get('evidence') or '')[:300]

    # 4n. Location counts re-read from the operator's own site
    # (verify_units.py, 2026-10-08). Sequence H tells 439 people "you run
    # several locations" on a number counted from OpenStreetMap, which is
    # somebody else's data. Jegil said plainly he did not trust the extraction,
    # and H is the largest segment we send.
    #
    # 423 sites read. 210 could be counted, and 181 of those confirmed 3+.
    #
    # This never overwrites units_seen and never blocks a row. Every site that
    # "contradicted" us returned exactly 2, never 1, which is the verifier's
    # own floor rather than a finding: kahwacoffee.com came back as 2 and
    # really does run 11. So a low read is the method failing, not the row.
    # It only ever adds a second, checkable source next to the first.
    for r in load('data/locations/site_units_verified.csv'):
        if r.get('outcome') != 'counted':
            continue
        h = host_of(r.get('website'))
        if not h:
            continue
        for row in m.values():
            if host_of(row.get('website')) == h:
                row['units_site'] = r.get('found', '')
                row['units_site_method'] = r.get('method', '')
                row['units_site_evidence'] = (r.get('evidence') or '')[:300]

    # 4s. Venues with no counter of their own (2026-10-10), found by reading
    # all 1,016 distinct opening lines rather than by any rule. Each one
    # passed every check we had: real business, real site, 3+ locations.
    # They are simply not places a self-ordering kiosk belongs.
    NOT_A_VENUE = {
        'admissions@findlay.edu':       'a university admissions inbox',
        'info@eatatstate.com':          'Michigan State campus dining',
        'corp@medievaltimes.com':       'dinner theatre, no walk-in counter',
        'questions@pinotspalette.com':  'paint-and-sip studio, not a restaurant',
        'business@yummy-future.com':    'builds barista robots, a competitor',
        'contact@taogroup.com':         'nightclub and hotel venue group',
        'chris.chin@acesushi.com':      'sushi counters inside grocery stores',
    }
    for e, why in NOT_A_VENUE.items():
        if e in m:
            m[e]['not_an_operator'] = 'not an operator: %s' % why

    # Whole brands with no walk-in counter (2026-10-19, Jegil's call).
    #
    # 7 Brew builds drive-thru stands with no indoor seating. A few sites add
    # a walk-up window, but the company's own expectation is about 1% of sales
    # through it. "Pye's kiosk takes walk-in orders at the counter" is a
    # format mismatch, not a weak pitch.
    #
    # Found while checking whether the Item 20 operating tables were worth
    # mining: 38 of the 40 multi-unit operators left in them were 7 Brew. Six
    # were already send-ready on sequence D.
    NO_COUNTER_BRAND = ('7 brew', '7brew')
    brandless = 0
    for r in m.values():
        name = (r.get('restaurant') or '').lower()
        dom = (r.get('domain') or '').lower()
        if any(b in name for b in NO_COUNTER_BRAND) or '7brew' in dom:
            r['not_an_operator'] = ('not an operator: drive-thru brand with '
                                    'no walk-in counter')
            brandless += 1
    if brandless:
        print('   %d blocked: 7 Brew, drive-thru with no counter' % brandless)

    # 4r. Franchisors and national foodservice contractors (2026-10-10).
    #
    # Everything in this pipeline assumes the reader owns a counter we can put
    # a kiosk on. These addresses belong to people who do not:
    #
    #   yum.com, rbi.com, inspirebrands.com, dunkinbrands.com
    #       the franchisor's head office. They do not buy equipment for one
    #       restaurant, and several of them sell a competing kiosk.
    #   aramark.com, sodexo.com, compass-usa.com, sysco.com
    #       national catering and distribution contractors, not operators.
    #   franchise@ / franchising@ / buyafranchise@ / *franchising.com
    #       the desk that SELLS franchises. Our email about reducing counter
    #       queues reaches someone whose job is recruiting franchisees.
    #
    # 23 send-ready rows on 2026-10-10. Not deleted, blocked with a reason, so
    # the decision stays readable later.
    NOT_AN_OPERATOR = re.compile(
        r'@(dunkinbrands|inspirebrands|aramark|compass-usa|sodexo|sysco|'
        r'usfoods|loves|jimmyjohns|yum|rbi|focusbrands)\.com$'
        r'|@[^@]*franchising\.[a-z]+$'
        r'|^(franchise|franchising|buyafranchise|franchisesales)[-._0-9]*@',
        re.I)
    blocked_corp = 0
    for e, row in m.items():
        if NOT_AN_OPERATOR.search(e):
            row['not_an_operator'] = 'not an operator'
            blocked_corp += 1
    if blocked_corp:
        print('   %d blocked: franchisor or national contractor' % blocked_corp)

    # 4q. People already in Pye's own CRM (hubspot_suppress.py, 2026-10-09).
    #
    # HubSpot holds 102,459 contacts going back to 2021. 117 of the 1,417
    # send-ready addresses are already in it by name: Dreamland BBQ, La Calle
    # Tacos, Sugarfire Smoke House, Portage Bay Cafe. Some are customers, some
    # are open deals, some are old conversations. A cold "Worth digitising the
    # counter?" into one of those is not a bounce you recover from, and it is
    # the client's own relationship we would be damaging, not ours.
    #
    # Same person blocks outright. Same company (219) does NOT: a colleague in
    # the CRM from 2022 is not a reason to skip the owner, and deciding that
    # for Jegil is not ours to do. Those are written to the row so a human sees
    # them in the workbook.
    hs_person, hs_company = set(), {}
    for r in load('data/hubspot_overlap.csv'):
        e = (r.get('email') or '').strip().lower()
        if r.get('kind') == 'same person':
            hs_person.add(e)
        elif e:
            hs_company[e] = '%s at %s (%s)' % (r.get('hs_name', ''),
                                               r.get('hs_company', ''),
                                               r.get('hs_stage', ''))
    # Ahmed's 6-month rule (2026-11-05): a contact sitting at stage `lead`
    # with no deal and no activity for six months is a list entry, not a
    # relationship, so it is mailed. hubspot_age.py holds the rule and the
    # data/hubspot_activity.csv it reads.
    import hubspot_age
    hs_activity = hubspot_age.load_activity()
    for e, row in m.items():
        if e in hs_person and hubspot_age.quiet(e, hs_activity):
            row['crm_status'] = ('in HubSpot, quiet %d+ days'
                                 % hubspot_age.QUIET_DAYS)
        elif e in hs_person:
            row['crm_status'] = 'already in HubSpot'
        elif e in hs_company:
            row['crm_status'] = 'colleague in HubSpot: %s' % hs_company[e][:120]

    # 4p. Evidence for POS labels the copy names but could not show
    # (pos_evidence_fill.py, 2026-10-09). Sequences E, E2, F and G put the
    # vendor in the subject line, and 51 send-ready rows carried a vendor with
    # pos_evidence empty: scrape passes that predate detect() returning its
    # matched string.
    #
    # Re-reading those 51 sites confirmed 45 with evidence and changed none, so
    # the labels were right and merely undocumented. Four no longer show any
    # vendor. Those lose the label rather than keep a claim nothing supports;
    # the row survives on whatever other trigger it has, or on none.
    for r in load('data/locations/pos_evidence_fill.csv'):
        h = host_of(r.get('website'))
        if not h:
            continue
        for row in by_host.get(h, ()):
            if r['outcome'] == 'confirmed' and not (row.get('pos_evidence') or '').strip():
                row['pos_evidence'] = (r.get('evidence') or '')[:200]
                row['pos_confidence'] = r.get('confidence') or row.get('pos_confidence')
            elif (r['outcome'] in ('gone', 'unreachable')
                    and row.get('pos_vendor')):
                # 'unreachable' was being ignored here until 2026-10-10, so a
                # site we could not read at all kept its label and kept the
                # vendor in the subject line. "We looked and found nothing"
                # and "we could not look" are different facts and the reason
                # records which it was, but they have the same consequence:
                # we cannot show a reader why we believe it, so we do not
                # assert it. karakhousecoffee.com failed on two separate days.
                row['not_their_page'] = (
                    'POS label %s %s'
                    % (row['pos_vendor'],
                       'no longer visible on their site' if r['outcome'] == 'gone'
                       else 'unverifiable, their site did not respond'))
                row['pos_vendor'] = row['pos_evidence'] = ''
                # The sequence has to go with the label. E, E2, F and G render
                # the vendor into the subject AND the first line, and nothing
                # recomputed the trigger after it was cleared, so three rows
                # sat in the 2026-10-09 export addressed "your  setup" and
                # "You're running  at Flying Star Cafe." An operator running
                # 3+ belongs in H, which names no POS; anyone smaller has no
                # claim left and loses the sequence instead.
                if row.get('sequence', '')[:2].strip() in ('E', 'E2', 'F', 'G'):
                    try:
                        n = int(row.get('units_seen') or 0)
                    except ValueError:
                        n = 0
                    if n >= 3:
                        row['signal'] = 'runs %d locations' % n
                        row['sequence'] = 'H - they run several locations'
                    else:
                        row['sequence'] = row['signal'] = ''

    # 4o. Drop a greeting name that is not a name (2026-10-09).
    #
    # The copy splits into a named and a no-name variant precisely because
    # Instantly has no fallback for an empty merge field. That split only works
    # if "has a first name" means "has something you can greet someone by".
    # An audit of the 1,416 send-ready rows found 21 where it did not:
    #
    #   "Hi CA,"          seven Dunkin' franchisees, a state code from the filing
    #   "Hi RTF,"         Burger King
    #   "Hi email,"       Hardee's
    #   "Hi via,"         Long John Silver's
    #   "Hi California,"  the restaurant inside Hogle Zoo
    #   "Hi Chef,"        twice
    #
    # Clearing the name here, before render_copy runs, moves the row into the
    # no-name variant, which opens on the observation instead of a greeting.
    # Nothing is lost: the business keeps its sequence and its signal.
    STATES = {'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA', 'HI',
              'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD', 'MA', 'MI',
              'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY', 'NC',
              'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT',
              'VT', 'VA', 'WA', 'WV', 'WI', 'WY', 'DC', 'PR'}
    GIVEN_BAD = {s.lower() for s in STATES} | {
        'chef', 'dr', 'mr', 'mrs', 'ms', 'miss', 'sir', 'owner', 'founder',
        'manager', 'president', 'director', 'corner', 'family', 'brothers',
        'sisters', 'team', 'staff', 'group', 'company', 'cafe', 'coffee',
        'kitchen', 'pizza', 'grill', 'bar', 'house', 'restaurant', 'email',
        'via', 'california', 'texas', 'florida', 'vegas', 'chicago', 'york',
        # town words the franchise extractor took for surnames
        'middletown', 'brook', 'city', 'town', 'village', 'park', 'heights',
        'springs', 'valley', 'ridge', 'creek', 'hill', 'hills', 'lake',
        'beach', 'point', 'plaza', 'mall', 'center', 'centre', 'square',
    }

    def greetable(first, last):
        """Both halves are checked, not just the greeting word.

        The first pass only looked at first_name and left 142 rows whose
        SURNAME was the broken half: "Palak AZ", "Nashib.Patel AZ",
        "Middletown DE", "Brook IL", "City MD". Those are franchise filings
        where the extractor took a town or a state code as the surname, and
        several first names are truncated mid-word ("Pradipkumar.Pat",
        "Swathi.Kudithipu"). A row like that is wrong even when the greeting
        happens to read normally, because the name is not this person's.
        """
        n = (first or '').strip()
        if len(n) < 2 or n.lower() in GIVEN_BAD or n.upper() in STATES:
            return False
        if re.search(r'\d', n) or not re.match(r"^[A-Z][a-z]", n):
            return False
        for part in (n, (last or '').strip()):
            if not part:
                continue
            # a trailing state code, as in "Palak AZ" or "Nashib.Patel AZ"
            bits = part.split()
            if any(b.upper() in STATES for b in bits):
                return False
            # a dot inside a word is where the extractor cut the name short
            if re.search(r'[A-Za-z]\.[A-Za-z]', part) or part.endswith('.'):
                return False
            if part.lower() in GIVEN_BAD:
                return False
        return True

    # A second reason to use the no-name variant, added 2026-10-10: the name
    # is a perfectly good name, but the INBOX cannot be shown to belong to the
    # person it names. "Hi Akshat," to catering@tc2go.com is the 1hotels shape
    # again. Whoever opens a shared inbox may not be Akshat, and a personal
    # greeting on a shared address reads as a mailmerge the moment it lands.
    #
    # Nothing is thrown away. The name stays on the row, and the row moves to
    # the no-name copy, which opens on the observation instead of a greeting.
    # That variant is not a downgrade; it is what 835 of our rows already get.
    # So the downside of being wrong here is zero and the upside is not
    # addressing a stranger by someone else's first name.
    #
    # The list is deliberately narrower than audit_send's: info/hello/hi and
    # the front-of-house desks, not words like "orders" or "sales" that are
    # already blocked outright as wrong-department inboxes.
    SHARED_INBOX = {
        'info', 'hello', 'hi', 'contact', 'contactus', 'enquiries', 'enquiry',
        'inquiries', 'inquiry', 'admin', 'office', 'mail', 'email', 'team',
        'staff', 'general', 'reception', 'frontdesk', 'guest', 'guests',
        'catering', 'events', 'event', 'bookings', 'reservations', 'eat',
        'franchise', 'franchising', 'hq', 'headquarters', 'corporate',
        # Added 2026-10-10 after the audit still found six. I had assumed
        # these were already blocked outright as wrong-department inboxes;
        # they are not, they are send-ready, so they need handling here.
        'order', 'orders', 'marketing', 'sales', 'press', 'media',
    }

    def shared_inbox(email):
        local = (email or '').split('@')[0].lower()
        parts = [p for p in re.split(r'[-._+0-9]+', local) if p]
        return local in SHARED_INBOX or any(p in SHARED_INBOX for p in parts)

    # Read by hand on 2026-10-10, all 388 greeted rows. Three the rules below
    # cannot reach, because the address is perfectly consistent with the name
    # we hold and the name itself is the problem.
    HAND_CHECKED = {
        # first and last are swapped: the address and the surname agree, and
        # both say Phil. We would have written "Hi Ott,".
        'phil@peaceloveandpizza.com': '',
        # "Arrow" is not a first name. a.makhani corroborates the initial, so
        # every rule passes it.
        'amakhani1991@gmail.com': '',
        # -bhai is a Gujarati honorific, roughly "brother". Warm from someone
        # who knows him, odd from a stranger selling kiosks.
        'patel_kalpesh_g@yahoo.com': 'Kalpesh',
        # first and last swapped, and the last name came through as the word
        # "and". The address says robinharris, so this is Robin Harris and we
        # were about to open "Hi Harris,". Robin is not written in rather than
        # inferred: the address is the only thing suggesting it, and inferring
        # a first name from an address is the mistake this map exists to stop.
        'robinharris@usa.com': '',
    }

    def corroborated(email, first, last):
        """Does the address itself support greeting THIS person by name?

        Four letters of either name somewhere in the local part. That covers
        the ordinary shapes, jsmith, john.smith, j.smith, smithj, johnsmith.

        A surname match alone is not enough, which the hand-read of all 388
        greeted rows showed on 2026-10-10. zach.rouleau10@gmail.com passed on
        "rouleau" and would have opened "Hi Carter,"; dineshthakker@ passed on
        "thakker" and would have opened "Hi Shashikala,". In both the address
        states a different human being than the one we were about to address.

        So when only the surname matches, whatever sits in front of it has to
        agree with the first name too: nothing at all (jones@, the surname by
        itself), a single initial that matches, or three shared leading
        letters so jayppatel still works for Jayantilal.
        """
        flat = re.sub(r'[^a-z]', '', (email or '').split('@')[0].lower())
        f = re.sub(r'[^a-z]', '', (first or '').strip().lower())
        l = re.sub(r'[^a-z]', '', (last or '').strip().lower())
        if not f or len(f) < 3:
            return False
        # The whole first name, at any length from three. The old test asked
        # for four letters, which missed ava in avalawrence@ and let the
        # surname branch pass it by accident.
        if f in flat:
            return True
        if not l or l[:4] not in flat:
            return False
        lead = flat[:flat.index(l[:4])]
        # Three leading letters is evidence: jayppatel for Jayantilal,
        # jig.suthar for Jignesh.
        #
        # A bare surname and a single initial are NOT, and both used to pass.
        # dmoon@genkisushiusa.com is David Moon and dmoon@grandluxcafe.com is
        # Douglas Moon: the address cannot tell them apart, so neither can we,
        # and the name came from a provider rather than from anything we can
        # check. Those rows take the no-greeting copy, which costs nothing.
        return len(lead) >= 3 and lead[:3] == f[:3]

    dropped = shared = uncorroborated = byhand = 0
    for e, r in m.items():
        if not r.get('first_name'):
            continue
        if e in HAND_CHECKED:
            fixed = HAND_CHECKED[e]
            r['name_dropped'] = ('%s %s (read by hand 2026-10-10)'
                                 % (r.get('first_name') or '',
                                    r.get('last_name') or ''))
            r['first_name'] = fixed
            if not fixed:
                r['last_name'] = ''
            byhand += 1
            continue
        if not greetable(r.get('first_name'), r.get('last_name')):
            r['name_dropped'] = ('%s %s' % (r.get('first_name') or '',
                                            r.get('last_name') or '')).strip()
            r['first_name'] = r['last_name'] = ''
            dropped += 1
        elif shared_inbox(e):
            r['name_dropped'] = ('%s %s (kept on the row; %s is a shared '
                                 'inbox, so this row takes the no-name copy)'
                                 % (r.get('first_name') or '',
                                    r.get('last_name') or '',
                                    e.split('@')[0]))
            r['first_name'] = r['last_name'] = ''
            shared += 1
        elif not corroborated(e, r.get('first_name'), r.get('last_name')):
            # The third reason, found 2026-10-10 by copy_check. The name is a
            # name and the inbox is personal, but NOTHING in the address
            # supports this being that person. 89 of 473 greeted rows, and
            # some were addressing a different human outright:
            #
            #   chris@everydaycoffee.net      greeted "Jennifer"
            #   jay@chunaragroup.com          greeted "Meharunnisa"
            #   gillian.goodman@loves.com     greeted "Joe"
            #   grp.us.az.gifts@mtygroup.com  greeted "Card"
            #
            # They come from FDD extraction, where a franchise entity's
            # officer was attached to whatever inbox the filing listed. We
            # cannot tell the right ones from the wrong ones at scale, and
            # the cost of being wrong is not symmetric: an un-greeted email
            # is the one 827 rows already get and reads perfectly well, while
            # calling Chris "Jennifer" ends that conversation permanently.
            r['name_dropped'] = ('%s %s (kept on the row; nothing in %s '
                                 'corroborates it, so this row takes the '
                                 'no-name copy)'
                                 % (r.get('first_name') or '',
                                    r.get('last_name') or '',
                                    e.split('@')[0]))
            r['first_name'] = r['last_name'] = ''
            uncorroborated += 1
    if dropped:
        print('   %d greeting names dropped as unusable' % dropped)
    if shared:
        print('   %d real names moved to no-name copy (shared inbox)' % shared)
    if byhand:
        print('   %d greetings corrected by hand' % byhand)
    if uncorroborated:
        print('   %d real names moved to no-name copy (address does not '
              'corroborate)' % uncorroborated)

    # 4k. What a human typed into the workbook (2026-09-27). Everything above
    # this line is machine-collected and is rebuilt from scratch every time.
    # These three columns are not: they are the only place to record that Jegil
    # said skip someone, or that a reply came in, and before this they had
    # nowhere to live except a chat thread.
    #
    # read_notes.py lifts them out of Pye-master.xlsx into data/notes.csv before
    # the rebuild overwrites it, and this merges them back on. 'do not contact'
    # becomes a real block a few dozen lines down, so the sheet can actually
    # stop a send rather than just record an opinion about one.
    import notes as _notes
    for e, n in _notes.load().items():
        if e in m:
            m[e].update(n)

    # 4i. The E/E2 split test is OVER, closed 2026-10-10 without running.
    #
    # It existed because neither Ahmed nor I could settle by argument whether
    # the cash wedge was the right one, so half of E was going to go out
    # without mentioning cash. Jegil answered it directly on 2026-10-09, asked
    # whether cash was worth saying: "Yes." He sells this, and he is the one
    # who hears what operators ask him.
    #
    # A test is for a question nobody can answer. This one had an answer, so
    # E2 folds back into E and every POS row gets the cash line. Nothing had
    # been sent, so nobody receives two different versions.
    for row in m.values():
        if row['sequence'].startswith('E2'):
            row['sequence'] = 'E - we can see their POS'

    # 5. review signal, wherever it has run
    for fn in ('data/review_signal_sample.csv', 'data/review_signal.csv'):
        for r in load(fn):
            e = (r.get('email') or '').strip().lower()
            if e not in m:
                continue
            row = m[e]
            row['reviews_read'] = r.get('reviews_read', '')
            if r.get('review_category'):
                row['review_category'] = r['review_category']
                row['review_share'] = r.get('review_share', '')
                row['review_evidence'] = (r.get('review_evidence') or '')[:200]
                if not row['sequence'] and r.get('sequence'):
                    row['sequence'] = r['sequence']
                    row['signal'] = 'reviews: ' + r['review_category']

    # 6. job signal, wherever it has run
    for r in load('data/job_signal.csv'):
        e = (r.get('email') or '').strip().lower()
        if e in m and r.get('job_confidence') == 'dated':
            m[e]['job_signal'] = 'hiring'
            m[e]['job_url'] = r.get('job_url', '')
            m[e]['job_age_days'] = r.get('job_age_days', '')
            if not m[e]['sequence']:
                m[e]['signal'] = 'hiring counter staff'
                m[e]['sequence'] = 'A - hiring counter staff'

    # 6b. Directory, platform and market pages (audit 2026-09-15).
    # Some rows' "website" is not the restaurant's own site: a Foodeist
    # directory listing, a vendor page inside French Market Chicago, a
    # Facebook page. Two consequences, handled separately:
    #   - a POS detected on that page belongs to the directory or the market,
    #     so it is no evidence about the restaurant: the POS trigger is removed.
    #   - an address on the directory's own domain (contact@foodeist.com)
    #     reaches the directory, not the restaurant: the row is not sendable.
    # A restaurant's own Square ordering site (name.square.site) is NOT on this
    # list: that page is theirs and its POS really is Square.
    NOT_THEIR_PAGE = re.compile(
        r'(^|\.)(foodeist\.com|allmenus\.com|menupix\.com|zmenu\.com|restaurantji\.com|'
        r'menuism\.com|sirved\.com|yelp\.com|tripadvisor\.com|zomato\.com|'
        r'restaurantguru\.com|facebook\.com|instagram\.com|linktr\.ee|'
        r'frenchmarketchicago\.com|business\.site|mapquest\.com|yellowpages\.com)$')
    NOT_THEIR_INBOX = re.compile(
        r'(^|\.)(foodeist\.com|allmenus\.com|menupix\.com|yelp\.com|grubhub\.com|'
        r'doordash\.com|ubereats\.com|seamless\.com|tripadvisor\.com|'
        r'frenchmarketchicago\.com)$')
    for row in m.values():
        if NOT_THEIR_PAGE.search(host_of(row.get('website'))) and row['sequence'][:1] in ('E', 'F', 'G'):
            row['pos_vendor'] = ''
            row['pos_confidence'] = ''
            row['signal'] = ''
            row['sequence'] = ''
            row['not_their_page'] = 'POS read from %s, not the restaurant\'s own site' % host_of(row.get('website'))
        if NOT_THEIR_INBOX.search(row['domain']) and row['sequence']:
            row['sequence'] = ''
            row['signal'] = ''
            row['not_their_page'] = 'address belongs to %s, not the restaurant' % row['domain']

    # 7. mailability, and the reason when the answer is no
    #
    # Some published addresses belong to a department that will never pass a
    # cold email to the owner: press@, jobs@, wholesale@, pictures@. Measured on
    # the send list 2026-09-13: 6 rows. Their sequence is cleared so no
    # send-ready definition can pick them up, and the reason is written down.
    WRONG_DEPT = {'press', 'pr', 'media', 'jobs', 'job', 'careers', 'hiring',
                  'hr', 'wholesale', 'pictures', 'photos', 'techs', 'tech',
                  'help', 'support', 'webmaster', 'billing', 'accounting',
                  'invoices', 'payroll', 'legal', 'privacy', 'donations',
                  'sponsorship', 'giftcards', 'noreply', 'no-reply',
                  # Found by the Instantly upload test, 2026-10-09:
                  # 1bb-guestexperience@1hotels.com was going out as "Hi
                  # Lauren, you run Tala Beach in Austin and a few more" to a
                  # hotel group's guest-experience desk. It passed because the
                  # old check only looked at the FIRST token, and the first
                  # token here is "1bb".
                  'guestexperience', 'guestservices', 'guestrelations',
                  'customerservice', 'customercare', 'custserv', 'comments',
                  'feedback', 'complaints'}
    # Before a wrong inbox loses its sequence, hand the signal to a real contact
    # at the same business that has none. The POS was detected on the domain,
    # not on wholesale@, so mike.eyre@vervecoffee.com deserves it just as much.
    by_domain = collections.defaultdict(list)
    for r in m.values():
        by_domain[r['domain']].append(r)
    for r in list(m.values()):
        local = r['email'].split('@')[0]
        # also job-irvine@, careers.sf@, hr_team@ (found 2026-09-16), and
        # EVERY token rather than only the first (2026-10-09): the department
        # word is not always at the front, as 1bb-guestexperience@ showed.
        # Digits are separators too, so 2-jobs@ and jobs2@ both split.
        parts = [p for p in re.split(r'[-._+0-9]+', local) if p]
        if (local in WRONG_DEPT or any(p in WRONG_DEPT for p in parts)) and r['sequence']:
            # The heir must pass the same test, or the signal just moves from
            # one department inbox to another on the same domain.
            def _ok(addr):
                lo = addr.split('@')[0].lower()
                bits = [p for p in re.split(r'[-._+0-9]+', lo) if p]
                return lo not in WRONG_DEPT and not any(p in WRONG_DEPT for p in bits)

            heir = next((x for x in by_domain[r['domain']]
                         if not x['sequence'] and _ok(x['email'])), None)
            if heir:
                for k in ('sequence', 'signal', 'pos_vendor', 'pos_confidence',
                          'units_seen', 'units_evidence', 'icp_band'):
                    if r.get(k) and not heir.get(k):
                        heir[k] = r[k]
            r['sequence'] = ''
            r['wrong_inbox'] = 'yes'
    # Permanent suppression. Opt-outs and addresses we have decided are not
    # operators at all.
    #
    # This is a hand-written file that NOTHING regenerates, and that is the
    # whole point. The obvious home for it was data/notes.csv, and on
    # 2026-10-14 four addresses were put there, including Cary Chastain at
    # Kairos who had just replied "stop". The next rebuild silently emptied
    # the file: read_notes.py rewrites notes.csv from the workbook, and the
    # workbook's note cells for those rows were blank, which it correctly
    # reads as "the human cleared this". The opt-out was sendable again
    # within the hour and nothing said so.
    #
    # An opt-out must not live anywhere a routine command can clear it.
    sup = 0
    for r in load('data/suppress.csv'):
        row = m.get(clean_address(r.get('email') or ''))
        if not row:
            continue
        row['suppressed'] = 'suppressed: %s' % (r.get('reason') or 'no reason given')
        sup += 1
    if sup:
        print('   %d suppressed (opt-outs and non-operators)' % sup)

    # Referrals: someone replied and named a colleague to contact instead.
    #
    # The referral inherits the company's firmographics from the row that
    # produced it rather than being researched again, so it carries the same
    # already-checked POS evidence, location count and sequence. Only the
    # person differs. `add` never overwrites a filled field, so a brand new
    # row takes all of it and an address we already knew is left alone.
    #
    # The referrer is then blocked, not merely demoted. Dedupe would hold them
    # back anyway while the referral outranks them, but that is a side effect:
    # if the referral ever bounced, dedupe would quietly pick the referrer
    # again and mail someone who asked us not to. The first case was Geoffrey
    # Meeker at French Truck Coffee, whose words were "this inbox is not
    # monitored so please contact them directly".
    refs = 0
    for r in load('data/referrals.csv'):
        src = clean_address(r.get('referred_by') or '')
        parent = m.get(src)
        if not parent:
            print('   referral skipped, referrer not in the master: %s' % src)
            continue
        # units_seen and units_evidence matter as much as the POS: the ICP
        # rule needs a location count, and the loaders that fill it run much
        # earlier than this block, so a referral added here would never
        # receive one. Without them Bobby Winston read as "Incentivio at
        # unknown location(s)" and was blocked as outside ICP, while Geoffrey
        # at the same company passed on 8 locations.
        inherit = {k: parent.get(k) for k in (
            'restaurant', 'legal_entity', 'city', 'state', 'metro', 'address',
            'website', 'phone', 'pos_vendor', 'pos_evidence',
            'pos_confidence', 'units_seen', 'units_evidence', 'icp_band',
            'unit_count', 'segment', 'signal', 'sequence')}
        add(m, r['email'], 'referral',
            first_name=r.get('first_name'), last_name=r.get('last_name'),
            title=r.get('title'), name_source='named in a reply',
            **inherit)
        # appended, not assigned: a reply naming two people would otherwise
        # leave the referrer's reason mentioning only whichever came last.
        said = parent.get('referral_block') or ''
        who = '%s, %s' % (r['email'], r.get('replied_on') or 'date not recorded')
        parent['referral_block'] = (
            (said + ' and ' + r['email']) if said
            else 'asked us to contact someone else (%s)' % who)
        refs += 1
    if refs:
        print('   %d referral(s) added, referrer(s) blocked' % refs)

    # Suppression ran above, before referrals existed, so a referral that
    # later said no was never suppressed. Sifrah at Avocaderia replied "We
    # are not interested" and still read as send-ready (2026-11-11).
    late = 0
    for r in load('data/suppress.csv'):
        row = m.get(clean_address(r.get('email') or ''))
        if row and not row.get('suppressed'):
            row['suppressed'] = 'suppressed: %s' % (r.get('reason') or 'no reason given')
            late += 1
    if late:
        print('   %d referral(s) suppressed after being added' % late)

    # Cold Stone, parked 2026-10-13 on Ahmed's instruction.
    #
    # Item 8 of their filing requires an approved equipment supplier and the
    # franchisor's own payment processor. Pye earns on processing, so a Cold
    # Stone franchisee cannot take the offer as it stands, and whether Pye
    # could become an approved supplier has never been asked.
    #
    # Given its own sequence so the segment is visible and can be switched
    # back on in one place, and blocked so nothing can mail it meanwhile.
    held = 0
    for r in m.values():
        if (r.get('restaurant') or '').strip().lower() == 'cold stone creamery':
            # Released 2026-10-14 on Ahmed's instruction. The hold stays in
            # the history because the reason for it has not gone away: Item 8
            # of their filing requires an approved equipment supplier and the
            # franchisor's own payment processor, and nobody has yet asked
            # Jegil whether Pye is an approved vendor for Cold Stone. A
            # franchisee who wants it may still have to ask corporate.
            #
            # They keep their own sequence rather than merging into D so the
            # segment stays measurable: if Cold Stone replies look different
            # from the rest of D, that is the answer to the vendor question
            # arriving by another route.
            r['sequence'] = 'CS - Cold Stone'
            held += 1
    if held:
        print('   %d Cold Stone rows, released into their own sequence' % held)

    # Catch-all addresses, held 2026-10-14 on Ahmed's instruction.
    #
    # A catch-all domain accepts mail for every address at it, real mailbox or
    # not, so a verifier asking "does this address exist" is told yes either
    # way. That is not a bad address, it is an unknown one, and the first live
    # send measured how unknown: of 24 sent, 3 bounced (12.5%) and 21 were
    # fine. All three bounces came from the Littrell list (3 of 16, 19%) and
    # none from our own website scrape (0 of 8), though 8 is far too small to
    # call our_scrape safe.
    #
    # Held rather than dropped. About 358 of these 409 are real people. The
    # reason to wait is that the 787 `ok` rows fill three full send days at
    # capacity, so holding costs no speed at all today, and in three days
    # there will be real bounce history on these domains plus the chance to
    # test the catch-alls in small batches split by source instead of
    # gambling 409 at once on a sample of 8.
    #
    # Releases are recorded in data/catch_all_released.csv by
    # release_catch_all.py and skipped here, because the hold below applies
    # to every catch-all row and would otherwise put back everything already
    # released. The first 99 were freed by editing master_with_copy.csv by
    # hand and the next rebuild would silently have re-held all of them.
    freed = set()
    for r in load('data/catch_all_released.csv'):
        e = (r.get('email') or '').strip().lower()
        if e:
            freed.add(e)
    ca = 0
    for r in m.values():
        if (r.get('verified_status') or '') != 'catch_all':
            continue
        if r['email'].strip().lower() in freed:
            continue
        r['catch_all_hold'] = ('held pending reputation: catch-all, '
                               'to be sent later in source-split batches')
        ca += 1
    if ca:
        print('   %d held: catch-all, to be released in batches '
              '(%d already released)' % (ca, len(freed)))

    for r in m.values():
        why = []
        if r.get('not_their_page'):
            why.append(r['not_their_page'])
        if r.pop('wrong_inbox', ''):
            why.append('wrong department inbox')
        if not r['sequence']:
            why.append('no signal')
        if r['mx_status'] == 'dead':
            why.append('dead domain')
        # 'not verified' is a note, not a block: it is the state every row is
        # in before MillionVerifier has run, and blocking on it would empty the
        # list. A verdict that says the address is bad does block.
        if not r['verified_status']:
            why.append('not verified')
        elif r['verified_status'] in VERIFY_BLOCK:
            why.append('failed verification (%s)' % r['verified_status'])
        if r.get('note_status') == 'do not contact':
            why.append('marked do not contact')
        if r.get('crm_status') == 'already in HubSpot':
            why.append('already in HubSpot')
        if r.get('not_an_operator'):
            why.append('not an operator')
        # popped, not read: the column list for the CSV is fixed, and a key
        # left on the row makes DictWriter refuse the whole file. wrong_inbox
        # above does the same thing for the same reason.
        hold = r.pop('cold_stone_hold', '')
        if hold:
            why.append(hold)
        ref = r.pop('referral_block', '')
        if ref:
            why.append(ref)
        cah = r.pop('catch_all_hold', '')
        if cah:
            why.append(cah)
        sp = r.pop('suppressed', '')
        if sp:
            why.append(sp)
        r['blocked_reason'] = '; '.join(why)
        r['mailable'] = 'yes' if not why else 'no'

    rows = sorted(m.values(), key=lambda r: (r['sequence'] == '', r['sequence'],
                                             r['source'], r['restaurant']))
    for r in rows:
        provenance.fill_unknown(r)      # found before provenance existed
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    print('{} unique contacts -> {}\n'.format(len(rows), a.out))
    print('by source:')
    for k, v in collections.Counter(r['source'] for r in rows).most_common():
        print('  {:16s} {:5d}'.format(k, v))
    print('\nby sequence:')
    for k, v in collections.Counter(r['sequence'] or '(none yet)'
                                    for r in rows).most_common():
        print('  {:34s} {:5d}'.format(k, v))
    print('\nwhat each row is still missing:')
    for k, v in collections.Counter(r['blocked_reason'] or '(nothing)'
                                    for r in rows).most_common():
        print('  {:34s} {:5d}'.format(k, v))
    named = sum(1 for r in rows if r['first_name'])
    print('\n  with a first name   {} ({:.0%})'.format(named, named / len(rows)))
    withpos = sum(1 for r in rows if r['pos_vendor'])
    print('  with POS detected   {} ({:.0%})'.format(withpos, withpos / len(rows)))


if __name__ == '__main__':
    main()
