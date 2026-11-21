"""Jegil's targeting rule, applied to every row that would be sent.

His answer on 2026-09-13, verbatim in substance:

  1. Single locations only on Shift4 or SpotOn.
  2. The eleven metros are fine for a start.
  3. Toast and every other POS only at 3 locations or more.

So a row passes when it runs 3+ locations (any POS), or when it runs a Shift4
or SpotOn POS (any size). SkyTab, Harbortouch, POSitouch, Restaurant Manager and
Future POS are all Shift4 brands.

`units_seen` is a floor counted inside our 11 metros, so a row that fails here
may be a real 3+ operator we have not counted yet. Failing rows are kept with
the reason written down, never deleted, so a better location count can bring
them back.

  python icp_rule.py ../master_with_copy.csv -o ../master_with_copy.csv
"""
import argparse
import collections
import csv

# Jegil, 2026-11-19: single site passes on "Shift4, Focus POS, Restaurant
# Manager, POSitouch, Future POS, SkyTab and SpotOn"; all other POS need 3+.
# Focus POS is new to this list (Shift4 owns it). Harbortouch stays: it is
# the old name of Shift4's own POS.
SHIFT4 = {'SkyTab', 'Shift4', 'Harbortouch', 'POSitouch', 'Restaurant Manager',
          'Future POS', 'Focus POS'}
SINGLE_OK = SHIFT4 | {'SpotOn'}
MIN_UNITS = 3

# pos_detect writes the ordering vendor into pos_vendor as well as the POS:
# its own docstring says the field "is usually but not always the POS". These
# names are never a POS, so reading one as the POS turns "we do not know what
# they run" into "we know, and it is wrong", and fails the row for a reason
# that was never true. The G copy sent to these rows claims no POS; it names
# the ordering tool they pay for and says "the POS you already use".
#
# Mirrors OWN_ORDERING in build_master.py. Olo is deliberately absent from
# both: unanchored matching once produced 137 "Olo" rows that were really Wix,
# so Olo only counts with a real olo.com link in pos_evidence.
ORDERING_NOT_POS = {'ChowNow', 'BentoBox', 'Popmenu', 'Incentivio',
                    'OrderExperience', 'Open Dining', 'WebOrder'}


def units(r):
    try:
        return int(r.get('units_seen') or 0)
    except ValueError:
        return 0


def verdict(r):
    # Franchisees are in, on Ahmed's call (2026-09-13): "we are not losing
    # anything". Jegil's rule was written about independents and never mentioned
    # franchise owners, and someone signing for a new franchise store is the
    # best-timed lead in the file whatever POS the franchisor dictates.
    # Cold Stone (CS) is the same case as D and was only failing because its
    # sequence letter differs. Both are people who have signed for a store
    # that has not opened, so they have no location count and no POS yet, and
    # a rule written around counting locations rejects the best-timed leads
    # in the file.
    #
    # Added 2026-10-14. Pye is NOT an approved Cold Stone vendor, and their
    # agreement requires equipment from an approved supplier plus the
    # franchisor's own processor. Jegil knows that and wants to approach them
    # anyway, which is his call to make, not ours. Recorded here so nobody
    # later reads this as an oversight.
    if (r.get('sequence') or '')[:2].strip() in ('D', 'CS'):
        return 'pass', 'franchisee opening a location'
    if units(r) >= MIN_UNITS:
        return 'pass', '{} locations'.format(units(r))
    if r.get('pos_vendor') in SINGLE_OK:
        return 'pass', 'single location on ' + r['pos_vendor']
    if r.get('pos_vendor') in ORDERING_NOT_POS:
        return 'pass', ('pays for {}; POS unknown, and the copy claims none'
                        .format(r['pos_vendor']))
    return 'fail', ('{} at {} location(s); needs 3+ or Shift4/SpotOn'
                    .format(r.get('pos_vendor') or 'unknown POS',
                            units(r) or 'unknown'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    c = collections.Counter()
    for r in rows:
        r['icp_verdict'] = ''
        # Clear this run's own previous mark before deciding again. Without
        # this the script only ever adds 'outside ICP' and never takes it
        # away, so a row that fails once stays blocked however the rule
        # changes, and relaxing the rule silently does nothing. Only our own
        # token is removed; every other blocker is left where it is.
        was = [x.strip() for x in (r.get('blocked_reason') or '').split(';')]
        kept = [x for x in was if x and x != 'outside ICP']
        if len(kept) != len([x for x in was if x]):
            r['blocked_reason'] = '; '.join(kept)
            if not kept:
                r['mailable'] = 'yes'
        if not r.get('sequence'):
            continue
        v, why = verdict(r)
        r['icp_verdict'] = '{}: {}'.format(v, why)
        c[v] += 1
        if v == 'fail':
            r['mailable'] = 'no'
            r['blocked_reason'] = '; '.join(
                x for x in [r.get('blocked_reason', ''), 'outside ICP'] if x)
    fields = list(rows[0].keys())
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    print('ICP rule: {} pass, {} fail'.format(c['pass'], c['fail']))


if __name__ == '__main__':
    main()
