"""One list of consumer mailbox domains, shared by everything that needs it.

It existed in two places and they had drifted. `restaurant_email.py` knew about
ten domains and `dedupe_business.py` knew about thirteen, so a restaurant
publishing `rojo@bellsouth.net` was thrown away by the scraper while an
identical address would have been treated as a personal inbox by the deduper.

This matters more than it sounds. Older independent US restaurants -- the exact
shape of business Pye sells to -- very often run the owner's ISP mailbox from
1998 as the business address. Dropping those drops the most owner-operated end
of the list.

A domain belongs here if mail on it is a *person's* mailbox rather than a
company's. That is the property both callers actually care about: the scraper
uses it to decide an address is worth keeping even though it is off-domain, and
the deduper uses it to decide that two addresses sharing this domain are not two
people at one business.
"""
import re
from urllib.parse import unquote

CONSUMER = {
    # the big four and their aliases
    'gmail.com', 'googlemail.com',
    'yahoo.com', 'ymail.com', 'rocketmail.com', 'yahoo.co.uk',
    'hotmail.com', 'outlook.com', 'live.com', 'msn.com', 'passport.com',
    'aol.com', 'aim.com', 'love.com', 'games.com',
    # Apple
    'icloud.com', 'me.com', 'mac.com',
    # US cable and telco mailboxes, which is where the old independents are
    'comcast.net', 'sbcglobal.net', 'att.net', 'bellsouth.net', 'verizon.net',
    'cox.net', 'charter.net', 'roadrunner.com', 'rr.com', 'twc.com',
    'earthlink.net', 'mindspring.com', 'optonline.net', 'optimum.net',
    'juno.com', 'netzero.net', 'windstream.net', 'embarqmail.com',
    'frontier.com', 'frontiernet.net', 'centurylink.net', 'q.com',
    'pacbell.net', 'ameritech.net', 'swbell.net', 'prodigy.net',
    'suddenlink.net', 'mchsi.com', 'cableone.net', 'wowway.com',
    'sanfranmail.com', 'nyc.rr.com', 'socal.rr.com', 'tampabay.rr.com',
    # privacy providers people genuinely run businesses from
    'protonmail.com', 'proton.me', 'pm.me', 'tutanota.com', 'fastmail.com',
    'hushmail.com', 'zoho.com', 'gmx.com', 'gmx.us', 'mail.com',
    'yandex.com', 'inbox.com',
}


def is_consumer(domain):
    d = (domain or '').strip().lower().lstrip('@')
    if d in CONSUMER:
        return True
    # roadrunner sold regional subdomains: socal.rr.com, nyc.rr.com, and dozens
    # more that are not worth enumerating one by one
    return d.endswith('.rr.com')


# Addresses that turn up on a restaurant's site without belonging to it. These
# are all font authors: their address rides along in the copyright header of a
# webfont, so any site using that font looks like it published them. The fixed
# scraper no longer reads stylesheets, but harvested files predate the fix, so
# the merge step screens them out as well.
NOT_A_BUSINESS = {
    'impallari@gmail.com',        # Pablo Impallari, Google Fonts
    'amkryukov@gmail.com',        # Alexey Kryukov, Old Standard
    'eduardo.tunni@gmail.com',    # Eduardo Tunni, Google Fonts
    'vernon@adamtype.com',
    'typedesign@gmail.com',
    'info@fontfabric.com',
    'hello@type-department.com',
    'contact@fontsquirrel.com',
}


def is_real_business_address(email):
    return (email or '').strip().lower() not in NOT_A_BUSINESS


# mailto: arrives whole, URL-encoded (mail%3a), or cut short by a scraper
# that split on the wrong character (mailt:, mail:). Measured 2026-09-13:
# 9 rows, 2 send-ready, e.g. '%20info@pudgiespizza.com', 'mailt%3ahello@...'.
_MAILTO = re.compile(r'^\s*(?:m(?:a(?:i(?:l(?:t(?:o)?)?)?)?)?)?:\s*', re.I)


# U+200B zero-width space, the other zero-width joiners, the BOM, a
# non-breaking space and the soft hyphen. All of them can sit inside a
# scraped address and none of them is visible in a terminal or a CSV.
_INVISIBLE = re.compile('[\u200b\u200c\u200d\u2060\ufeff\xa0\u00ad]')


def clean_address(value):
    """Strip what rides along with an address scraped out of a page.

    Three shapes seen in the real harvest:

      mailto:info@freedmansla.com?subject=hey greekman's!
          the scheme and the whole query string
      info@trejosdonuts.com;catering@trejostacos.com
          two addresses in one field, take the first
      homekitchen84@gmail,com
          a comma where the restaurant meant a dot, on their own site

    The first two are ours to clean up. The third is somebody else's typo, and
    repairing it is a judgement: `gmail,com` is not a domain and never will be,
    so a comma sitting where the last dot belongs is read as the typo it is.
    Anything less obvious is left alone and fails validation instead.
    """
    # Zero-width and other invisible characters, stripped first because
    # nothing downstream can see them. info@pepes.com arrived from a
    # scraped page with a leading U+200B (2026-10-10): it read as a
    # normal address everywhere, passed verification and reached the
    # send list, where it would have been rejected on upload or
    # bounced. It also defeated the shared-inbox check, because the
    # local part was '\u200binfo' rather than 'info'.
    e = _INVISIBLE.sub('', value or '')
    e = unquote(e).replace(chr(92), ' ').strip()  # %20, %3a, stray backslash
    e = _MAILTO.sub('', e).strip()
    e = e.lstrip('/')          # protocol-relative debris: //info@x.com
    e = e.split(';')[0]                       # two addresses in one field
    if ',' in e and '@' in e.split(',', 1)[1]:
        e = e.split(',')[0]                   # comma-separated list
    for cut in ('?', '&', '#', ' ', '<', '>', '"', "'"):
        e = e.split(cut)[0]
    e = e.strip().strip('.,;:').lower()
    if '@' in e:
        local, _, dom = e.partition('@')
        # a scraper ran the address into the next word (waylandsyard.com.terms)
        # or dropped a letter (pierozekbrooklyn.om). Measured 2026-09-14.
        dom = re.sub(r'\.(com|net|org)\.(terms|privacy|policy|contact|about|menu|home)$',
                     r'.\1', dom)
        dom = re.sub(r'\.om$', '.com', dom)
        if '.' not in dom and ',' in dom:     # gmail,com
            dom = dom.replace(',', '.')
        e = local + '@' + dom
    return e
