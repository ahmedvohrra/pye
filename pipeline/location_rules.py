"""Rules for trusting a location count read off a restaurant's website.

Audited 2026-09-13 on 15 random rows that qualified on this count alone: about
12 were right. The two wrong shapes, each with a rule here:

  1. The site is another brand's. "Dog House Grill" pointed at
     firestonegrill.com, so we counted Firestone Grill's locations.
     -> site_matches_name(): the domain must carry a distinctive word of the
        restaurant's name. Generic words (grill, house, cafe...) do not count.

  2. Street text garbled by the scraper: "2386 cary 2325 NC 27519",
     "9961 venice 1020 CA 90291". The first fix cut every address with a bare
     number in the street, and that deleted real locations: Goodberry's lists
     7 distinct ZIPs and was counted as 2, Mama Margie's ("Interstate 10",
     "Loop 1604") went from 4 to 0.
     -> count_addresses(): the ZIP is reliable even when the street is not.
        Clean addresses count individually. A garbled one counts only when its
        ZIP is not already covered, so a garbled duplicate of a known store
        (House of Pies, "9961 venice 1020" beside "1020 venice") adds nothing.

The count is recomputed from the saved evidence, which holds up to 8 addresses.
A count above 8 cannot fall below 3 by losing junk it never stored, so the
recompute is exact for every row where the threshold is at stake.
"""
import re
from urllib.parse import urlparse

GENERIC = {'the', 'and', 'of', 'restaurant', 'restaurants', 'bar', 'grill',
           'cafe', 'kitchen', 'co', 'company', 'eatery', 'house', 'food',
           'foods', 'bistro', 'lounge', 'pub', 'tavern', 'deli', 'bakery',
           'coffee', 'pizza', 'pizzeria', 'tacos', 'taco', 'bbq', 'grocers',
           'shop', 'market', 'express', 'llc', 'inc', 'group', 'brewing',
           'brew', 'lunch', 'bowls', 'burger', 'burgers', 'sushi', 'ramen',
           'thai', 'mexican', 'italian', 'chinese', 'indian', 'new', 'york',
           'la', 'sf', 'nyc', 'chicago', 'los', 'angeles', 'san', 'street'}
JUNK_STREET = {'order', 'make', 'call', 'click', 'open', 'visit', 'reserve',
               'book', 'text', 'email', 'hours', 'minutes', 'min', 'people',
               'guests', 'address', 'now', 'online', 'directions'}
ORDINAL = re.compile(r'^\d+(st|nd|rd|th)$')


def _label(website):
    host = urlparse(website if '//' in (website or '') else '//' + (website or '')).netloc
    host = host.lower().split(':')[0]
    if host.startswith('www.'):
        host = host[4:]
    return re.sub(r'[^a-z0-9]', '', host.rsplit('.', 1)[0]) if '.' in host else host


FREEMAIL = {'gmail.com', 'yahoo.com', 'hotmail.com', 'aol.com', 'outlook.com',
            'icloud.com', 'comcast.net', 'att.net', 'me.com', 'msn.com',
            'live.com', 'sbcglobal.net', 'verizon.net'}


def _fuzzy(restaurant, label):
    import difflib, unicodedata
    name = unicodedata.normalize('NFKD', restaurant or '').encode('ascii', 'ignore').decode().lower()
    words = re.findall(r'[a-z0-9]+', name.replace("'", ''))
    NUM = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6',
           'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'eleven': '11',
           'twelve': '12', 'eighteen': '18', 'twenty': '20'}
    digits = ''.join(NUM.get(w, w) for w in words)
    compact = ''.join(words)
    if digits != compact and (digits in label or re.sub(r'(\d)1(\d)', r'\1\2', digits) in label):
        return True
    if not compact:
        return True
    if compact in label or label in compact:
        return True
    initials = ''.join(w[0] for w in words if w not in ('the', 'of'))
    initials_and = ''.join('and' if w == 'and' else w[0]
                           for w in words if w not in ('the', 'of'))
    for ini in (initials, initials_and):     # bsbwillowglen, eatcba, eandjbbq
        if len(ini) >= 2 and ini in label:
            return True
    for w in words:
        if len(w) >= 4 and w not in GENERIC:
            stem = w[:max(4, len(w) - 2)]                     # groundworks -> groundwor
            if stem in label:
                return True
            for i in range(len(label) - len(w) + 1):          # margierite ~ marguerite
                if difflib.SequenceMatcher(None, w, label[i:i + len(w)]).ratio() >= 0.8:
                    return True
    return difflib.SequenceMatcher(None, compact, label).ratio() >= 0.6


def site_matches_name(restaurant, website, email_domain=''):
    """False only when nothing links the counted site to this contact.

    History (2026-09-14): name-only matching discarded 50 rows that were the
    operator's own site under an abbreviation (nohsc, eatcba). Requiring the
    email domain to equal the site then discarded 66, mostly sister domains of
    the same operator (blacktap.com / blacktapnyc.com, sweetchick.com /
    sweetchicklife.com) and Square ordering pages. The audit's real wrong rows
    (Dog House Grill -> firestonegrill.com, Vini e Olii -> locandany.com) fail
    every signal below, so any single one is enough.
    """
    import difflib
    label = _label(website)
    if not label:
        return True
    host0 = urlparse(website if '//' in (website or '') else '//' + (website or '')).netloc.lower()
    host0 = host0[4:] if host0.startswith('www.') else host0
    if host0 in _verified_owners():
        return True
    host = urlparse(website if '//' in (website or '') else '//' + (website or '')).netloc.lower()
    host = host[4:] if host.startswith('www.') else host
    dom = (email_domain or '').lower()
    if dom and dom not in FREEMAIL:
        if dom == host or host.endswith('.' + dom) or dom.endswith('.' + host):
            return True
        dlabel = re.sub(r'[^a-z0-9]', '', dom.rsplit('.', 1)[0])
        site = label.replace('squaresite', '').replace('square', '')
        if len(dlabel) >= 4 and (dlabel in label or (len(site) >= 4 and site in dlabel)):
            return True
        if difflib.SequenceMatcher(None, dlabel, site).ratio() >= 0.75:
            return True
    return _fuzzy(restaurant, label)


def _verified_owners():
    """Sites checked by hand to belong to the restaurant despite the name.

    data/locations/site_owner_verified.csv: host, restaurant, evidence.
    KazuNori runs handrollbar.com ("KazuNori: The Original Hand Roll Bar").
    """
    import csv, os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data',
                        'locations', 'site_owner_verified.csv')
    if not os.path.exists(path):
        return set()
    return {r['host'].strip().lower() for r in csv.DictReader(open(path, encoding='utf-8-sig'))}


def _parse(a):
    parts = a.split()
    if len(parts) < 4:
        return None
    return parts[0], parts[1:-2], parts[-1]


def count_addresses(evidence):
    """(count, kept addresses). See rule 2 in the module docstring."""
    clean, garbled = [], []
    for a in (evidence or '').split('|'):
        a = ' '.join(a.split())
        parsed = _parse(a)
        if not parsed:
            continue
        num, street, zipc = parsed
        if num.startswith('0') or (street and street[0] in JUNK_STREET):
            continue
        if any(w.isdigit() and not ORDINAL.match(w) for w in street):
            garbled.append((a, zipc))
        else:
            clean.append((a, num, zipc))
    keys, zips, kept = set(), set(), []
    for a, num, zipc in clean:
        if (num, zipc) not in keys:
            keys.add((num, zipc))
            zips.add(zipc)
            kept.append(a)
    for a, zipc in garbled:
        if zipc not in zips:
            keys.add(('?', zipc))
            zips.add(zipc)
            kept.append(a)
    return len(keys), kept


def clean_evidence(evidence):
    """The addresses that count as distinct locations."""
    return count_addresses(evidence)[1]


def trusted_count(units_site, evidence):
    """The site count after junk and duplicates are removed.

    The evidence column stores at most 8 addresses. When the site listed more,
    the addresses we never saw are assumed to be as clean as the ones we did.
    """
    try:
        n = int(units_site)
    except (TypeError, ValueError):
        return None
    raw = [a for a in (evidence or '').split('|') if a.strip()]
    good, _ = count_addresses(evidence)
    if n > len(raw):
        return good + (n - len(raw))
    return good
