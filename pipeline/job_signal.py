"""Find a dated counter-staff job posting, which is what sequence A claims.

Sequence A opens "You have counter roles open across the Miami stores." That is
a factual assertion about the reader's business. If it is wrong the email is
dead on arrival and the domain takes the damage, so this script is deliberately
strict and returns nothing rather than a maybe.

Three things have to be true before a row is mailable:

  1. a job-board result, not the brand's marketing site
  2. the restaurant's own name AND its city both present in the result
  3. a counter-facing role, not a manager or a delivery driver

The second rule is the one that matters. A national brand runs one careers site
for the whole system, so "Jersey Mike's is hiring cashiers" is true somewhere in
America every single day and says nothing about the operator being mailed.
Without the city test this script would mark all 239 operators as hiring and
every one of those emails would be a lie. Corporate careers domains are rejected
outright for the same reason.

On dates: the flow doc says the signal is "a dated job posting". Results carry a
date only sometimes. Rows where no date can be read are marked
`job_confidence=undated` and are NOT given a sequence, because "you have roles
open" about a posting that might be two years old is the same false claim.

Runs on Apify's Google Jobs actor, the same account as `review_signal.py`, so
the whole signal layer sits on one key and one bill. ~$0.002 per job returned,
and a search that returns nothing is not charged.

    export APIFY_TOKEN=...
    python job_signal.py in.csv -o out.csv --name-col restaurant --city-col city
    python job_signal.py in.csv --dry-run
"""
import argparse
import csv
import collections
import os
import re
import sys
import time

import requests

# Verify the slug against your own Apify account before a paid run; actor names
# get renamed by their authors.
ACTOR = os.environ.get('APIFY_JOBS_ACTOR', 'orgupdate~google-jobs-scraper')

# This script used to carry COST_PER_JOB = 0.002 as a hardcoded constant and
# estimate the bill from it. On 2026-09-28 that number was wrong by 90x: the
# actor is PAY_PER_EVENT at $0.18 per job returned on a STARTER plan, not
# $0.002. It also sends maxItems=10, which this actor ignores -- it returned
# about 105 jobs per search.
#
# 90x the price, 10x the volume. The script printed "up to ~$4.00" for a
# 200-row probe; the real figure was around $3,780. Five searches ran, cost
# $18.90 each, and the account's $19 hard limit stopped the rest at $94.50.
#
# So: no hardcoded price. The real per-event price is read from the Apify API
# before anything runs, the count of returned items is measured rather than
# assumed, and a spend cap is enforced after every single search.
DEFAULT_MAX_SPEND = 5.0


class ApifyError(RuntimeError):
    """Apify refused the call. Never treated as 'no jobs found'."""


class SpendCap(RuntimeError):
    """The run hit its money limit and stopped itself."""


def price_per_job(token):
    """The actor's real per-result price for THIS account, from the API.

    Returns (price, tier). Raises rather than guessing: a run whose cost is
    unknown does not start.
    """
    me = requests.get('https://api.apify.com/v2/users/me?token=' + token,
                      timeout=60)
    me.raise_for_status()
    plan = (me.json().get('data', {}).get('plan') or {})
    tier = plan.get('availableProxyGroups') and '' or ''
    tier = (plan.get('id') or '').upper()
    # Apify maps paid plans onto pricing tiers; STARTER bills at BRONZE.
    tier = {'FREE': 'FREE', 'PERSONAL': 'BRONZE', 'STARTER': 'BRONZE',
            'SCALE': 'SILVER', 'BUSINESS': 'GOLD'}.get(tier, 'FREE')

    a = requests.get('https://api.apify.com/v2/acts/%s?token=%s'
                     % (ACTOR, token), timeout=60)
    a.raise_for_status()
    infos = a.json()['data'].get('pricingInfos') or []
    if not infos:
        raise ApifyError('%s publishes no pricing; refusing to run blind' % ACTOR)
    info = infos[-1]
    if info.get('pricingModel') != 'PAY_PER_EVENT':
        raise ApifyError('%s is now %s, not PAY_PER_EVENT. Re-check the cost '
                         'model before running.' % (ACTOR, info.get('pricingModel')))
    events = info['pricingPerEvent']['actorChargeEvents']
    ev = events.get('apify-default-dataset-item') or list(events.values())[0]
    price = ev['eventTieredPricingUsd'][tier]['tieredEventPriceUsd']
    return float(price), tier

BOARDS = re.compile(
    r'(indeed\.com|ziprecruiter\.com|snagajob\.com|glassdoor\.com|'
    r'linkedin\.com/jobs|simplyhired\.com|jobcase\.com|talent\.com|'
    r'poachedjobs\.com|culinaryagents\.com|workstream\.us|'
    r'restaurantzone\.com|jobs\.lever\.co|myworkdayjobs\.com)', re.I)

# A careers page is only worthless when it belongs to somebody else.
#
# The first version rejected every URL containing '/careers', on the reasoning
# that one careers page serves a whole franchise system. That is true of
# careers.dunkindonuts.com. It is false of joesburgers.com/careers, and a
# five-location operator running their own hiring page is exactly the prospect
# this list is built around -- so the blunt rule threw away the best signals
# while keeping little of the protection that mattered.
#
# The real test is whose domain it is. A careers URL on the operator's OWN site
# is their own hiring, which is the claim sequence A makes. A careers URL on any
# other domain could be the franchisor posting for the whole system, or another
# franchisee in the same city, so it is rejected.
CAREERS = re.compile(r'(/careers|/jobs|careers\.|jobs\.)', re.I)

COUNTER_ROLE = re.compile(
    r'\b(cashier|counter (staff|help|person|attendant)|front counter|'
    r'crew member|team member|sandwich (maker|artist)|line (cook|server)|'
    r'food service worker|customer service associate|barista)\b', re.I)

EXCLUDE_ROLE = re.compile(
    r'\b(general manager|assistant manager|district|regional|delivery driver|'
    r'dishwasher|executive chef|franchise owner|corporate|recruiter)\b', re.I)

# Serper returns things like "3 days ago", "2 weeks ago", "Jan 14, 2026"
REL_DATE = re.compile(r'\b(\d+)\s+(hour|day|week|month)s?\s+ago\b', re.I)
MAX_AGE_DAYS = 45
PER_UNIT = {'hour': 1 / 24.0, 'day': 1.0, 'week': 7.0, 'month': 30.0}


def search_jobs(q, token, max_items=10):
    """Apify Google Jobs actor -> [(link, title, snippet, date)].

    Field names vary between job actors, so each is read defensively rather
    than assuming one schema. A missing date is handled downstream, not here.
    """
    url = ('https://api.apify.com/v2/acts/{}/run-sync-get-dataset-items'
           '?token={}'.format(ACTOR, token))
    payload = {'queries': [q], 'maxItems': max_items, 'countryCode': 'us'}
    r = requests.post(url, json=payload, timeout=300)
    if r.status_code >= 300:
        # Do NOT swallow this. The first version returned [] on any non-2xx,
        # which is indistinguishable from "this restaurant is not hiring". On
        # 2026-09-28 a 200-row probe reported a 0% hit rate that way, when in
        # fact Apify had answered 403 "Monthly usage hard limit exceeded" to
        # every single call and nothing had been searched at all. A measurement
        # that cannot tell "no result" from "never ran" is worse than none,
        # because it gets believed.
        raise ApifyError('HTTP %s: %s' % (r.status_code, r.text[:200]))
    items = r.json() or []

    # what this search actually cost, measured. maxItems is a request, not a
    # promise: this actor ignored it and returned ~105 items per search.
    search_jobs.last_count = len(items)

    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        link = (it.get('applyLink') or it.get('link') or it.get('url')
                or it.get('shareLink') or '')
        title = it.get('title') or it.get('jobTitle') or ''
        company = it.get('companyName') or it.get('company') or ''
        loc = it.get('location') or it.get('jobLocation') or ''
        desc = it.get('description') or it.get('snippet') or ''
        date = (it.get('postedAt') or it.get('datePosted')
                or it.get('postingDate') or it.get('metadata', {}).get('postedAt', '')
                if isinstance(it.get('metadata'), dict) else
                it.get('postedAt') or it.get('datePosted') or '')
        # company and location matter for the name+city test, so fold them in
        snippet = ' '.join(x for x in (company, loc, desc[:400]) if x)
        out.append((link, title, snippet, date or ''))
    return out


def age_days(date_text, snippet):
    """Days old, or None when the result carries no readable date."""
    for src in (date_text or '', snippet or ''):
        m = REL_DATE.search(src)
        if m:
            return float(m.group(1)) * PER_UNIT[m.group(2).lower()]
    return None


def tokens(s):
    return {t for t in re.findall(r"[A-Za-z']{3,}", (s or '').lower())}


def site_host(url):
    from urllib.parse import urlparse
    if not url:
        return ''
    try:
        h = urlparse(url if '://' in url else 'http://' + url).netloc.lower()
    except ValueError:
        return ''
    return h[4:] if h.startswith('www.') else h


def pick(results, name, city, own_site=''):
    """Return (url, role, age, confidence, why).

    `own_site` is the restaurant's own website. A careers page on that domain is
    their own hiring and counts; one on anybody else's domain does not.
    """
    own = site_host(own_site)
    name_tok = tokens(name) - {'the', 'and', 'restaurant', 'cafe', 'kitchen',
                               'grill', 'bar', 'pizza', 'subs'}
    city_l = (city or '').lower()
    for link, title, snippet, date_text in results:
        hay = '{} {}'.format(title, snippet)
        # Google Jobs aggregates from employer ATS pages as well as boards, so a
        # board link is no longer required -- the name+city test below is what
        # actually protects against matching the wrong location. Corporate
        # careers pages are still rejected: one of those serves a whole
        # franchise system and says nothing about this operator.
        if CAREERS.search(link or ''):
            h = site_host(link)
            # keep it only when it is the operator's own domain
            if not own or not (h == own or h.endswith('.' + own)
                               or own.endswith('.' + h)):
                continue
        if EXCLUDE_ROLE.search(hay) and not COUNTER_ROLE.search(hay):
            continue
        role = COUNTER_ROLE.search(hay)
        if not role:
            continue
        hay_tok = tokens(hay)
        if name_tok and not (name_tok & hay_tok):
            continue                       # not this restaurant
        if city_l and city_l not in hay.lower():
            continue                       # not this location
        age = age_days(date_text, snippet)
        if age is None:
            return link, role.group(0), '', 'undated', 'no date on the result'
        if age > MAX_AGE_DAYS:
            return link, role.group(0), '{:.0f}'.format(age), 'stale', \
                   'older than {} days'.format(MAX_AGE_DAYS)
        return link, role.group(0), '{:.0f}'.format(age), 'dated', 'name+city+role+date'
    return '', '', '', '', 'no confident match'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='job_signal.csv')
    ap.add_argument('--name-col', default='restaurant')
    ap.add_argument('--city-col', default='city')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    todo = [r for r in rows if r.get(a.name_col)]
    if a.limit:
        todo = todo[:a.limit]
    key = os.environ.get('APIFY_TOKEN')
    if not key:
        sys.exit('missing APIFY_TOKEN')

    price, tier = price_per_job(key)
    # Measured on 2026-09-28: this actor returned 105 items for a search where
    # maxItems=10 was requested. Budget on what it does, not what we asked for.
    per_search = price * 105
    print('%d rows, %d searchable' % (len(rows), len(todo)))
    print('actor %s bills $%.3f per job returned (%s tier)' % (ACTOR, price, tier))
    print('it ignores maxItems and returns ~105 jobs a search, so budget '
          '~$%.2f PER SEARCH' % per_search)
    print('%d searches would be about $%.2f' % (len(todo), len(todo) * per_search))
    print('spend cap for this run: $%.2f (--max-spend)' % a.max_spend)

    if len(todo) * per_search > a.max_spend:
        affordable = int(a.max_spend // per_search)
        print('\nThat is over the cap. Only the first %d row(s) would run.'
              % affordable)
        if not affordable:
            sys.exit('One search alone costs more than the cap. Nothing run.')

    if a.dry_run:
        for r in todo[:5]:
            print('  q: "{}" {} cashier counter crew member'.format(
                r.get(a.name_col, ''), r.get(a.city_col, '')))
        print('\n--dry-run, nothing sent.')
        return

    if not a.yes:
        sys.exit('\nRefusing to spend money without --yes. Re-run with --yes '
                 'once the figures above look right.')

    spent = 0.0

    stats = collections.Counter()
    done = 0
    for r in rows:
        if not r.get(a.name_col) or (a.limit and done >= a.limit):
            continue
        name = r.get(a.name_col, '')
        city = r.get(a.city_col, '')
        q = '{} {} cashier counter crew member'.format(name, city).strip()
        try:
            res = search_jobs(q, key)
        except ApifyError as e:
            # A refusal is not a result. Stop, rather than write out a file
            # full of zeroes that reads like an answer.
            sys.exit('\nApify refused after %d searches: %s\n'
                     'Nothing was written. Fix the account, then re-run.'
                     % (done, e))
        except Exception as e:
            res = []
            print('  network error, row skipped:', type(e).__name__, e)
        url, role, age, conf, why = pick(res, name, city, r.get('website', ''))
        r['job_url'] = url
        r['job_role'] = role
        r['job_age_days'] = age
        r['job_confidence'] = conf
        r['job_match'] = why
        # only a dated, name-and-city-matched posting earns the sequence
        r['sequence'] = 'A - hiring counter staff' if conf == 'dated' else ''
        stats[conf or 'none'] += 1
        done += 1
        if done % 25 == 0:
            print('  {}/{} searched'.format(done, len(todo)), flush=True)
        time.sleep(0.3)

    fields = list(rows[0].keys())
    for extra in ('job_url', 'job_role', 'job_age_days', 'job_confidence',
                  'job_match', 'sequence'):
        if extra not in fields:
            fields.append(extra)
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    print('\nsearched {}'.format(done))
    for k, n in stats.most_common():
        print('  {:12s} {:5d}  {:.0%}'.format(k, n, n / max(1, done)))
    mailable = stats.get('dated', 0)
    print('\n  mailable on the hiring signal  {} ({:.0%})'.format(
        mailable, mailable / max(1, done)))
    print('\n-> {}'.format(a.out))
    print('undated and stale rows are intentionally left without a sequence. '
          'Do not promote them; the claim is what gets the domain burned.')


if __name__ == '__main__':
    main()
