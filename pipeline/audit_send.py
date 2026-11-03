"""Read every send-ready row looking for the thing that embarrasses us.

Written after the Instantly upload test on 2026-10-09 surfaced
1bb-guestexperience@1hotels.com, which was about to receive "Hi Lauren, you run
Tala Beach in Austin and a few more". It passed every existing check: it had a
sequence, a verified address, a location count and rendered copy. The only
thing wrong with it was that it was obviously wrong to a human reading it.

So this does not re-check the pipeline's own rules. It looks for rows where the
FACTS WE ASSERT and the ROW WE HOLD disagree, which is the shape every mistake
so far has had:

  a hotel or a caterer described as a restaurant operator
  a first name attached to an inbox that cannot belong to a person
  a greeting name that appears nowhere in the address
  a POS named in the subject with no evidence string behind it
  an operator told they run N locations when their own site shows fewer
  copy that still contains a placeholder

Nothing here is deleted. Each finding is written out with the row so a human
decides. A check that quietly drops rows is how a list gets smaller for reasons
nobody can reconstruct later.

  python audit_send.py
  python audit_send.py -o ../build/audit.csv
"""
import argparse
import collections
import csv
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

# Words in a trading name that mean this is probably not a restaurant whose
# counter we can put a kiosk on.
NOT_A_RESTAURANT = re.compile(
    r'\b(hotel|hotels|resort|inn|motel|lodge|spa|casino|country club|'
    r'golf club|hospital|university|college|school|academy|church|'
    r'stadium|arena|airport|airline|cruise|catering co|caterers|'
    r'distribut|wholesale|foods inc|food service|association|'
    r'chamber of commerce|tourism|convention|staffing|recruit|'
    r'consult|realty|real estate|property|management group|'
    r'holdings|capital|ventures|insurance|law firm)\b', re.I)

# An inbox that cannot be a single person, so a first name on it is a guess.
IMPERSONAL = re.compile(
    r'\b(info|hello|hi|contact|contactus|enquir|inquir|admin|office|mail|'
    r'email|team|staff|general|reception|front ?desk|orders?|catering|'
    r'events?|bookings?|reservations?|guest|customer|service|support|'
    r'marketing|sales|franchis|corporate|hq|headquarters)\b', re.I)


def host(u):
    if not u:
        return ''
    try:
        h = urlparse(u if '://' in u else 'http://' + u).netloc.lower()
    except ValueError:
        return ''
    return h[4:] if h.startswith('www.') else h


def checks(r):
    """-> list of (severity, what) for one row. Empty means nothing found."""
    out = []
    email = (r.get('email') or '').strip()
    local = email.split('@')[0].lower()
    dom = email.split('@')[-1].lower()
    first = (r.get('first_name') or '').strip()
    last = (r.get('last_name') or '').strip()
    name = (r.get('restaurant') or '').strip()
    seq = r.get('sequence', '')[:2].strip()

    m = NOT_A_RESTAURANT.search(name)
    if m:
        out.append(('high', 'business name says "%s", may not be a restaurant'
                    % m.group(0)))

    # A greeting name on an inbox that is plainly a department. This is the
    # 1hotels case: a real person's name bolted onto guestexperience@.
    if first and IMPERSONAL.search(local):
        out.append(('high', 'greeting "%s" on an impersonal inbox (%s@)'
                    % (first, local)))

    # A personal-looking inbox whose name shares nothing with the contact.
    if first and not IMPERSONAL.search(local) and len(local) > 2:
        flat = re.sub(r'[^a-z]', '', local)
        if (first.lower()[:4] not in flat
                and (not last or last.lower()[:4] not in flat)):
            out.append(('low', 'name "%s %s" does not appear in %s@'
                        % (first, last, local)))

    # The subject line names their POS. If no evidence string was stored we
    # cannot show the reader why we believe it.
    if seq in ('E', 'E2', 'F', 'G') and r.get('pos_vendor') and not r.get('pos_evidence'):
        out.append(('med', 'copy names %s with no evidence string on the row'
                    % r['pos_vendor']))

    # Their own site showed fewer locations than we tell them they have.
    try:
        seen = int(r.get('units_seen') or 0)
        site = int(r.get('units_site') or 0)
    except ValueError:
        seen = site = 0
    if seq == 'H' and site and seen and site < seen and site >= 3:
        out.append(('low', 'we say %d locations, their site shows %d'
                    % (seen, site)))

    # The email is on a different domain from the website we read the signal
    # off. The POS was detected on the site, not on this inbox.
    wdom = host(r.get('website'))
    if wdom and dom and wdom != dom and not (wdom in dom or dom in wdom):
        out.append(('low', 'email on %s but signal read from %s' % (dom, wdom)))

    for f in ('touch1_subject', 'touch1_body', 'touch2_body', 'touch3_body',
              'touch4_body'):
        body = r.get(f) or ''
        # {{sendingAccountFirstName}} is Instantly's own, resolved per
        # sending mailbox at send time, and belongs here. Only OUR
        # placeholders are faults. The bare double-brace pattern flagged
        # all 1,300 rows the moment the signoff was added (2026-10-10).
        probe = body.replace('{{sendingAccountFirstName}}', '')
        if re.search(r'\{\{|\[TK\]|\[PRICE\]|\[X\]|\bTBD\b|  +,', probe):
            out.append(('high', 'unfilled placeholder in %s' % f))
            break
        if re.search(r'\bHi ,|\bHi\s*$', body, re.M):
            out.append(('high', 'empty greeting in %s' % f))
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--out',
                    default=os.path.join(ROOT, 'build', 'audit.csv'))
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r)]

    found, tally = [], collections.Counter()
    for r in rows:
        for sev, what in checks(r):
            found.append((sev, what, r))
            tally[(sev, what.split(' (')[0].split(' "')[0])] += 1

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['severity', 'finding', 'email', 'restaurant', 'city',
                    'state', 'sequence', 'website'])
        for sev, what, r in sorted(found, key=lambda x: ('high med low'.split()
                                                         .index(x[0]), x[1])):
            w.writerow([sev, what, r['email'], r['restaurant'], r['city'],
                        r['state'], r['sequence'][:2].strip(), r['website']])

    rowset = {id(r) for _, _, r in found}
    print('%d send-ready rows, %d findings on %d rows'
          % (len(rows), len(found), len(rowset)))
    print()
    for (sev, what), c in sorted(tally.items(),
                                 key=lambda x: ('high med low'.split()
                                                .index(x[0][0]), -x[1])):
        print('  %-5s %-62s %4d' % (sev, what[:62], c))
    print('\n-> %s' % a.out)


if __name__ == '__main__':
    main()
