"""Pull a random sample of send-ready rows so a human can check our claims.

Jegil's words on the call: "too many people have promised me results and got
nothing, I'm still not confident on the data you extracted." No further
explaining fixes that. The only thing that does is him opening a few websites
himself and seeing whether what we say about them is true.

The sample is RANDOM within each sequence, at a fixed seed. Picking the rows
with the cleanest evidence would produce a check that proves nothing, which is
the exact thing he is afraid of. If a weak row is in the sample, it belongs in
the sample.

Each row gives the reader one thing to do and one answer to expect, so the
check is a yes or a no rather than a judgement:

  E, E2   open the site, click Order Online, you should land on <vendor>
  H       open the site, find their locations page, you should count 3+
  G, F    open the site, their ordering runs through <vendor>
  D       the franchise filing names them as signed but not yet open

  python spot_check.py -o ../build/pye-spot-check.csv
  python spot_check.py -n 30 --seed 7
"""
import argparse
import collections
import csv
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

COLS = ['#', 'restaurant', 'city', 'state', 'website',
        'what we claim', 'what to check', 'the evidence on file',
        'email we hold', 'verified', 'correct? (yes/no)']


def check_line(r):
    """One instruction and one expected answer, per sequence."""
    seq = r['sequence'][:2].strip()
    vendor = r.get('pos_vendor') or ''
    units = r.get('units_seen') or ''
    # "click Order Online" alone produces false NOs. Marination's Toast link
    # sits on /menu, not the homepage, and a reader told to check the homepage
    # would have marked a correct row wrong. A check that fails on a true row
    # is worse than no check.
    # The instruction has to match the evidence we actually hold, not the
    # sequence in general. 86 of the 692 rows that name a POS were detected
    # from a GIFT CARD page on the vendor's own domain, not from an ordering
    # link: order.toasttab.com/egiftcards/..., squareup.com/gift/...,
    # egiftcards.spoton.com/... Those are real evidence, because a vendor only
    # issues gift cards for its own customers, but telling the reader to look
    # for an ordering link sends him to a page that may run on something else.
    # He would then mark a correct row wrong, which is worse than no check.
    ev = (r.get('pos_evidence') or '')
    gift = re.search(r'gift', ev, re.I)
    if seq in ('E', 'E2'):
        if gift:
            return ('They run %s' % vendor,
                    'Open the site and find their gift card page. It runs on '
                    '%s, which only issues gift cards for its own customers.'
                    % vendor)
        return ('They run %s' % vendor,
                'Find their ordering link (homepage, Menu or Order page). '
                'It should go to %s.' % vendor)
    if seq == 'H':
        return ('They run %s locations' % units,
                'Open the site, find their locations page. You should count '
                'at least %s.' % units)
    if seq == 'G':
        if gift:
            return ('They pay for ordering through %s' % vendor,
                    'Open the site and find their gift card page. It runs on '
                    '%s.' % vendor)
        return ('They pay for ordering through %s' % vendor,
                'Find their ordering link (homepage, Menu or Order page). '
                'It should go to %s, not DoorDash.' % vendor)
    if seq == 'F':
        return ('They take orders through %s' % vendor,
                'Open the site. Ordering should hand off to %s.' % vendor)
    if seq == 'D':
        return ('Signed for a new location, not open yet',
                'Search cards.web.commerce.state.mn.us for %s, open the Clean '
                'FDD, and look at Item 20.' % (r.get('restaurant') or ''))
    return (r.get('signal') or '', 'Open the site and judge for yourself.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--out',
                    default=os.path.join(ROOT, 'build', 'pye-spot-check.csv'))
    ap.add_argument('-n', type=int, default=20)
    ap.add_argument('--seed', type=int, default=3)
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r)]

    # spread the sample over the sequences in proportion to the real mix, so
    # the check covers what we actually send rather than one easy segment
    by = collections.defaultdict(list)
    for r in rows:
        by[r['sequence']].append(r)
    rng = random.Random(a.seed)
    picked = []
    for seq, group in sorted(by.items()):
        want = max(1, round(a.n * len(group) / len(rows)))
        rng.shuffle(group)
        picked += group[:want]
    rng.shuffle(picked)
    picked = picked[:a.n]

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for i, r in enumerate(picked, 1):
            claim, todo = check_line(r)
            ev = (r.get('pos_evidence') or r.get('units_evidence')
                  or r.get('signal') or '')
            w.writerow({
                '#': i,
                'restaurant': r['restaurant'],
                'city': r['city'],
                'state': r['state'],
                'website': r['website'],
                'what we claim': claim,
                'what to check': todo,
                'the evidence on file': ev[:180],
                'email we hold': r['email'],
                'verified': r['verified_status'],
                'correct? (yes/no)': '',
            })

    print('%d rows sampled from %d send-ready -> %s'
          % (len(picked), len(rows), a.out))
    for seq, n in collections.Counter(r['sequence'] for r in picked).most_common():
        print('   %-42s %d' % (seq, n))
    print('\nseed %d. Re-run with a different --seed for a fresh sample; the '
          'point is that nobody chose which rows.' % a.seed)


if __name__ == '__main__':
    main()
