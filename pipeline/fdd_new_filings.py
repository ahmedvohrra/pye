"""Find FDD filings on Minnesota CARDS that we have not screened yet.

The 2026 food universe (data/fdd/fdd_food_brand_universe.csv, 372 brands) is
fully screened and every A/B brand is extracted. Two things still bring new
leads:
  1. brands that file for the first time, or that the earlier searches missed
     (CARDS caps a search at a few thousand rows)
  2. a newer filing for a brand we already did (next year's FDD lists a fresh
     signed-not-open table)

This runs several content searches on CARDS (Clean FDD, this year and last),
then:
  - appends brands we have never screened to the universe file, so the normal
    fdd_screen_batch.py / fdd_extract_batch.py pick them up
  - lists newer filings of brands we already extracted, for a manual re-run
Free: CARDS is a public state registry. Writes build/reports/fdd-new-<date>.csv.

  python pipeline/fdd_new_filings.py            # report only
  python pipeline/fdd_new_filings.py --apply    # also append new brands to the universe
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import cards_lib                                             # noqa: E402

FDD = os.path.join(ROOT, 'data', 'fdd')
UNIVERSE = os.path.join(FDD, 'fdd_food_brand_universe.csv')
SCREEN = os.path.join(FDD, 'fdd_brand_screen.csv')
NONFOOD = os.path.join(FDD, 'non_restaurant_brands.csv')
REPORTS = os.path.join(ROOT, 'build', 'reports')

# Content words that appear in a food franchise's FDD. The 2026 universe came
# from "menu items" and "food"; the rest widen the net past the row cap.
TERMS = ['menu items', 'food', 'restaurant', 'quick service', 'beverages',
         'pizza', 'coffee', 'bakery', 'drive-thru', 'catering']


FOOD_TERMS = {'food', 'restaurant', 'quick service', 'beverages', 'pizza', 'coffee',
              'bakery', 'drive-thru', 'catering'}
# CARDS content search is full text: a plumber's FDD can say "food". A filing
# counts as food only if it mentions menu items AND another food term, or its
# name says food, and its name does not say it is something else.
FOOD_NAME = re.compile(r'pizz|burger|chicken|taco|grill|cafe|café|coffee|bagel|donut|'
                       r'doughnut|bakery|bake|kitchen|eats|wings|sub\b|subs\b|sandwich|deli|'
                       r'tea\b|boba|juice|smoothie|ice cream|frozen|yogurt|creamery|bbq|'
                       r'barbecue|steak|seafood|sushi|ramen|noodle|pho\b|bowl|salad|'
                       r'restaurant|diner|bistro|cantina|mexican|italian|philly|cheesesteak|'
                       r'hot dog|pretzel|cookie|cupcake|crepe|waffle|pancake|breakfast|'
                       r'brew|tap|pub\b|bar\b|eatery|food|express', re.I)
NOT_FOOD = re.compile(r'\binn\b|hotel|suites|motel|lodge|resort|studios|rent a car|car wash|'
                      r'plumb|heating|air condition|hvac|electric|roof|clean|maid|pest|'
                      r'mosquito|lawn|pool|junk|moving|painting|restoration|packouts|'
                      r'home ?care|caregiver|senior|autism|therapy|health|medical|dental|'
                      r'vision|fitness|gym|yoga|salon|hair|nail|spa\b|wax|massage|'
                      r'tutor|math|learning|academy|school|education|child care|daycare|'
                      r'real estate|realty|insurance|tax|staffing|printing|print|sign|'
                      r'striping|transmission|auto|tire|oil change|pet|dog|k-9|grooming|'
                      r'storage|shipping|travel|mobility|textiles|kitchen guard|'
                      r'kitchen & bath|bath|countertop|cabinet|flooring|closet|granite|'
                      r'coach|training|trampoline|tanning|soap|tint|hyatt|best western|'
                      r'schwab|golf|padel|arcade|yard|drawers|bark|radiator|residenc|'
                      r'homes|blow dry|barre|bodybar|pilates|crunch|area representative|'
                      r'aire serv|carstar|collision|entertainment|'
                      # leaked through on the 2026-11-21 run
                      r'adventure park|trampoline|urban air|\biv\b|hydrate|iv bar|grout|'
                      r'spenga|cycle|boxing|martial|swim|sports|soccer|skate|'
                      r'bounce|playground|escape room|bowling|axe|tattoo|lash|brow|tan\b|'
                      # leaked through on the 2026-11-28 run
                      r'filta|environmental|kitchen solutions', re.I)


SUFFIX = re.compile(r'\b(franchising|franchise|franchisor|systems?|international|intl|'
                    r'llc|l l c|inc|incorporated|corp|corporation|co|company|lp|ltd|'
                    r'holdings|group|usa|america|restaurants?|the|donuts)\b')


def key(name):
    k = re.sub(r'[^a-z0-9 ]', '', (name or '').lower().replace("'", ''))
    k = re.sub(r'\s+', ' ', SUFFIX.sub(' ', k)).strip()
    return k if len(k) >= 3 else ''


def clean(name):
    return re.sub(r'\s+', ' ', (name or '').split('\n')[0]).strip(' "\';')


def is_food(brand, franchisor, hits):
    name = brand + ' ' + franchisor
    if NOT_FOOD.search(name):
        return False
    return ('menu items' in hits and hits & FOOD_TERMS) or bool(FOOD_NAME.search(name))


def rows(path):
    return list(csv.DictReader(open(path, encoding='utf-8-sig'))) if os.path.exists(path) else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    year = dt.date.today().year
    universe = rows(UNIVERSE)
    have_doc = {r['doc'] for r in universe}
    # keyed by a normalised brand AND a normalised franchisor, because CARDS
    # spells the same brand several ways (DUNKIN / DUNKIN' / Dunkin')
    have_year = {}
    for r in universe:
        for b in (key(r['brand']), key(r.get('franchisor'))):
            if b:
                have_year[b] = max(have_year.get(b, 0), int(r['year'] or 0))
    for r in rows(SCREEN):
        if (r.get('fdd_year') or '').isdigit():
            for b in (key(r['brand']), key(r.get('franchisor'))):
                if b:
                    have_year[b] = max(have_year.get(b, 0), int(r['fdd_year']))
    nonfood = {r['brand'].strip().upper() for r in rows(NONFOOD)}

    found, hits, failed = {}, {}, []
    for y in (year, year - 1):
        for t in TERMS:
            try:
                recs = cards_lib.search(year=str(y), content=t)
            except Exception as e:                          # one bad search is not fatal
                print('  search %s %r failed: %s' % (y, t, str(e)[:80]), flush=True)
                failed.append('%s %s' % (y, t))
                time.sleep(60)
                continue
            time.sleep(15)                                  # be gentle: CARDS rate-limits
            print('  %s %-14r %4d filings' % (y, t, len(recs)), flush=True)
            for r in recs:
                if r['url'] and r['doc'] not in have_doc:
                    r['brand'], r['franchisor'] = clean(r['brand']), clean(r['franchisor'])
                    found.setdefault(r['doc'], r)
                    hits.setdefault(r['doc'], set()).add(t)

    new_brand, newer = [], []
    skipped = 0
    for r in found.values():
        b = r['brand'].strip().upper()
        y = int(r['year'] or 0)
        if b in nonfood or not is_food(r['brand'], r['franchisor'], hits[r['doc']]):
            skipped += 1
            continue
        known = [have_year[k] for k in (key(r['brand']), key(r['franchisor'])) if k in have_year]
        if not known:
            new_brand.append(r)
        elif y > max(known):
            newer.append(r)
    # one row per brand: the newest filing
    def newest(lst):
        best = {}
        for r in lst:
            b = r['brand'].strip().upper()
            if b not in best or int(r['year'] or 0) > int(best[b]['year'] or 0):
                best[b] = r
        return sorted(best.values(), key=lambda r: r['brand'])
    new_brand, newer = newest(new_brand), newest(newer)

    os.makedirs(REPORTS, exist_ok=True)
    out = os.path.join(REPORTS, 'fdd-new-%s.csv' % dt.date.today().isoformat())
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['status', 'brand', 'franchisor', 'year', 'doc', 'pdf_url'])
        for r in new_brand:
            w.writerow(['new brand', r['brand'], r['franchisor'], r['year'], r['doc'], r['url']])
        for r in newer:
            w.writerow(['newer filing of a brand we did', r['brand'], r['franchisor'],
                        r['year'], r['doc'], r['url']])

    if a.apply and new_brand:
        with open(UNIVERSE, 'a', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            for r in new_brand:
                w.writerow([r['brand'], r['franchisor'], r['year'], r['doc'], r['url']])
    if failed:
        print('WARNING: %d of %d searches failed (%s). Results are incomplete; '
              'do not read 0 as "nothing new".' % (len(failed), 2 * len(TERMS), ', '.join(failed)))
    print('%d filings not food, skipped' % skipped)
    print('%d new brands%s, %d newer filings of brands we did -> %s' % (
        len(new_brand), ' (added to the universe)' if a.apply and new_brand else '',
        len(newer), out))


if __name__ == '__main__':
    main()
