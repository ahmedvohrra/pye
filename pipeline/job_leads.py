"""Turn an Indeed job dataset into candidate operators for sequence A.

This is the opposite direction to job_signal.py. That script took the list we
already had and asked "is this operator hiring?". This one starts from the job
posting and builds a new list from it, which is the plan agreed on 2026-10-10:
the operator posts a counter role, and we reach them while they are still
deciding how to fill it.

The job posting is a better starting point than a name, because it carries the
employer's own website. That removes the single worst problem in this project:
guessing a domain from a company name was measured at a 5% real hit rate and a
55% wrong-company rate, so any row without a website here is DROPPED rather
than guessed at.

Nothing in this script spends money. It reads a dataset that has already been
scraped and decides which rows are worth enriching, because enrichment is the
expensive step (~$0.09 per verified email) and the scrape is not
($0.05 per 1,000 jobs on the Starter plan). Filtering before enriching is the
whole point of the ordering.

    python job_leads.py dataset.json                 # the report only
    python job_leads.py dataset.json -o candidates.csv
"""
import argparse
import collections
import csv
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')

# Head offices and national contractors. Nobody at these addresses owns a
# counter we can put a kiosk on, and several of them sell a competing one.
# Same list as build_master.py's 4r rule, kept here because this list is built
# before that script ever sees it.
FRANCHISOR = re.compile(
    r'(^|\.)(dunkinbrands|inspirebrands|aramark|compass-usa|sodexo|sysco|'
    r'usfoods|yum|rbi|focusbrands|mcdonalds|subway|starbucks|chipotle|'
    r'wendys|burgerking|tacobell|kfc|pizzahut|dominos|papajohns|'
    r'chickfila|panerabread|dennys|ihop|applebees|olivegarden)\.com$', re.I)

# The job was posted by somebody who fills roles for a living, not by the
# operator. Their interest in a kiosk is zero and mailing them spends
# reputation for nothing.
STAFFING = re.compile(
    r'staffing|recruit|talent|employment\s+agency|personnel|workforce|'
    r'temp\s+agency|manpower|adecco|randstad|aerotek|robert\s+half|'
    r'kelly\s+services|express\s+pros|labor\s+ready|job\s+corps', re.I)

# A cashier works in a lot of places that are not restaurants. Indeed's own
# industry string is the cheapest filter we have; occupations back it up.
FOOD_WORDS = re.compile(
    r'restaurant|food|beverage|dining|cafe|coffee|bakery|pizza|deli|'
    r'catering|grill|kitchen|eatery|bar\b|brewery|juice|ice\s*cream|'
    r'sandwich|taco|sushi|burger|hospitality', re.I)

# Places that sell food but have no counter we can serve, or buy centrally.
NOT_A_RESTAURANT = re.compile(
    r'grocery|supermarket|convenience\s+store|gas\s+station|fuel|'
    r'pharmacy|hospital|school\s+district|university|casino\s+resort|'
    r'cinema|theater|stadium|airport\s+authority|cruise', re.I)


def dig(d, *path):
    """Nested lookup that returns None instead of raising on a missing key."""
    for k in path:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def host(url):
    """The bare hostname, lowercased, www stripped. '' when there isn't one."""
    u = (url or '').strip().lower()
    if not u:
        return ''
    u = re.sub(r'^https?://', '', u)
    u = u.split('/')[0].split('?')[0].split(':')[0]
    return re.sub(r'^www\.', '', u).strip('.')


def known_domains():
    """Every domain already on the main list, so we do not mail twice."""
    path = os.path.join(ROOT, 'master_with_copy.csv')
    if not os.path.exists(path):
        return set()
    seen = set()
    with io.open(path, encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            for k in ('domain', 'website'):
                h = host(r.get(k))
                if h:
                    seen.add(h)
    return seen


def load(path):
    """Apify hands back either a JSON array or one JSON object per line."""
    raw = io.open(path, encoding='utf-8').read().strip()
    if not raw:
        return []
    if raw[0] == '[':
        return json.loads(raw)
    return [json.loads(ln) for ln in raw.splitlines() if ln.strip()]


def classify(job, already):
    """Why this job is or is not a candidate. One reason, the first that hits.

    Order matters: the cheapest and most certain disqualifiers come first, so
    the report reads as a funnel rather than a pile of overlapping counts.
    """
    name = (dig(job, 'company', 'name') or '').strip()
    site = host(dig(job, 'company', 'urls', 'website'))
    industry = (dig(job, 'company', 'industry') or '')
    parent = dig(job, 'company', 'parentEmployer', 'name') or ''
    blob = ' '.join([name, industry, parent])

    if not name:
        return 'no employer name', site
    if STAFFING.search(blob):
        return 'staffing agency', site
    if not site:
        # Deliberate: see the module docstring. Guessing a domain from a name
        # was measured wrong more often than right.
        return 'no company website', site
    if FRANCHISOR.search(site):
        return 'franchisor head office', site
    if NOT_A_RESTAURANT.search(blob):
        return 'not a restaurant counter', site
    if industry and not FOOD_WORDS.search(blob):
        return 'industry is not food', site
    if not industry and not FOOD_WORDS.search(blob):
        return 'no industry, name says nothing about food', site
    if site in already:
        return 'already on the main list', site
    if dig(job, 'signals', 'isExpired'):
        return 'posting already expired', site
    return 'candidate', site


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dataset', help='the Apify run dataset, .json')
    ap.add_argument('-o', '--out', default=None,
                    help='write the candidates to this CSV')
    a = ap.parse_args()

    jobs = load(a.dataset)
    if not jobs:
        sys.exit('dataset is empty: %s' % a.dataset)
    already = known_domains()

    verdicts = collections.Counter()
    industries = collections.Counter()
    by_domain = {}
    for j in jobs:
        why, site = classify(j, already)
        verdicts[why] += 1
        if why != 'candidate':
            continue
        industries[dig(j, 'company', 'industry') or '(none)'] += 1
        # One row per operator, not per posting. An operator advertising four
        # counter roles is one lead with a stronger signal, not four leads.
        row = by_domain.setdefault(site, {
            'domain': site,
            'restaurant': dig(j, 'company', 'name') or '',
            'website': dig(j, 'company', 'urls', 'website') or '',
            'city': dig(j, 'location', 'city') or '',
            'state': dig(j, 'location', 'state') or '',
            'company_size': dig(j, 'company', 'size') or '',
            'indeed_locations': dig(j, 'locationCount') or '',
            'postings': 0,
            'job_titles': set(),
            'job_keys': [],
            'posted': dig(j, 'dates', 'onIndeed') or dig(j, 'dates', 'posted') or '',
            'job_url': dig(j, 'urls', 'indeed') or '',
            'num_hires': dig(j, 'signals', 'numHires') or '',
            'urgent': bool(dig(j, 'signals', 'isUrgentHire')),
            'high_volume': bool(dig(j, 'signals', 'isHighVolumeHiring')),
        })
        row['postings'] += 1
        t = dig(j, 'title', 'text')
        if t:
            row['job_titles'].add(t.strip())
        if j.get('id'):
            row['job_keys'].append(j['id'])

    print('%d postings in the dataset' % len(jobs))
    print()
    print('what happened to each posting')
    for why, n in verdicts.most_common():
        print('  %6d  %5.1f%%  %s' % (n, 100.0 * n / len(jobs), why))
    print()
    cands = list(by_domain.values())
    print('%d candidate postings collapse to %d distinct operators'
          % (verdicts['candidate'], len(cands)))
    if not cands:
        print('\nnothing survived. Change the keyword before spending again.')
        return
    print()
    print('top industries among candidates')
    for ind, n in industries.most_common(8):
        print('  %6d  %s' % (n, ind))
    print()
    multi = [c for c in cands if c['postings'] > 1]
    print('%d operators posted more than one counter role' % len(multi))
    print('%d flagged urgent, %d flagged high-volume hiring'
          % (sum(1 for c in cands if c['urgent']),
             sum(1 for c in cands if c['high_volume'])))
    print()
    print('NOT yet checked, and each costs something:')
    print('  - how many locations each operator runs (ICP gate)')
    print('  - whether a contactable address exists (~$0.09 per verified email)')
    print('  - whether the domain is already in HubSpot')

    if a.out:
        cols = ['domain', 'restaurant', 'website', 'city', 'state',
                'company_size', 'indeed_locations', 'postings', 'job_titles',
                'job_keys', 'posted', 'job_url', 'num_hires', 'urgent',
                'high_volume']
        with io.open(a.out, 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for c in sorted(cands, key=lambda r: -r['postings']):
                c = dict(c)
                c['job_titles'] = '; '.join(sorted(c['job_titles']))
                c['job_keys'] = ';'.join(c['job_keys'])
                w.writerow(c)
        print()
        print('%d operators -> %s' % (len(cands), a.out))


if __name__ == '__main__':
    main()
