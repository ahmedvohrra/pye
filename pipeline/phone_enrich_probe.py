"""Measure what a phone lookup actually costs, before buying any at scale.

We hold keys for two waterfall providers already, BetterContact and FullEnrich,
bought for email. Both can also return a mobile number, and the only thing in
the way is a flag. What neither of them publishes through the API is the price
of flipping that flag: a phone costs more credits than an email on both, and
nowhere does either say how many more.

gtm-enrich hardcodes 0.049 and 0.055 a row for these two. Those are the email
prices and they are a guess for phones. A hardcoded price is how a $0.002
constant turned into $94.50 of Apify charges on 28 September, so this does not
guess. It reads the balance, buys the smallest number of lookups that can
answer the question, and reads the balance again. The difference IS the price.

Two rows per provider. That is enough to price it and not enough to matter if
the answer is bad.

  python phone_enrich_probe.py --dry        show what it would send, spend nothing
  python phone_enrich_probe.py --yes        actually spend
"""
import argparse
import collections
import csv
import json
import random
import os
import re
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

ENRICH_ENV = os.path.join(ROOT, '..', 'gtm-enrich', '.env')
# The job id, written the moment it is issued. A 25-row BetterContact run was
# killed at a 30 minute limit on 2026-10-03 with the id only ever on stdout,
# which left a job running on their side that we could not collect: there is no
# endpoint that lists past requests. Nothing was charged, so it cost nothing
# this time. Writing it first costs nothing either.
RUNS = os.path.join(ROOT, 'build', 'phone_probe_runs.json')

BC_RUN = 'https://app.bettercontact.rocks/api/v2/async'
BC_ACCOUNT = 'https://app.bettercontact.rocks/api/v2/account'
FE_RUN = 'https://app.fullenrich.com/api/v2/contact/enrich/bulk'
FE_CREDITS = 'https://app.fullenrich.com/api/v1/account/credits'

STATES = {'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA', 'HI',
          'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD', 'MA', 'MI',
          'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY', 'NC',
          'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT',
          'VT', 'VA', 'WA', 'WV', 'WI', 'WY', 'DC', 'PR'}
STOP = {'to', 'at', 'on', 'in', 'of', 'and', 'the', 'for', 'llc', 'inc',
        'corp', 'dba', 'jr', 'sr', 'ii', 'iii', 'coffee', 'donuts', 'pizza'}


def usable_name(f, l):
    """The FDD extraction produced names like 'RTF to' and 'Ankita TX'.

    50 rows carry a state code where a surname belongs. Sending those to a
    provider spends a credit on a lookup that cannot succeed, so they are cut
    here rather than paid for.
    """
    for part in ((f or '').strip(), (l or '').strip()):
        if (part.upper() in STATES or part.lower() in STOP or len(part) < 2
                or re.search(r'\d', part)
                or not re.match(r"^[A-Za-z][A-Za-z.'\- ]*$", part)
                or part[0].islower()):
            return False
    return True


def env(path):
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding='utf-8'):
            if '=' in line and not line.strip().startswith('#'):
                k, _, v = line.strip().partition('=')
                out[k] = v.strip().strip('"\'')
    return out


def remember(provider, job_id):
    jobs = {}
    if os.path.exists(RUNS):
        try:
            jobs = json.load(open(RUNS, encoding='utf-8'))
        except ValueError:
            jobs = {}
    jobs[provider] = job_id
    os.makedirs(os.path.dirname(RUNS), exist_ok=True)
    json.dump(jobs, open(RUNS, 'w', encoding='utf-8'), indent=2)
    print('  job id %s saved to %s' % (job_id, os.path.basename(RUNS)), flush=True)


def recall(provider):
    if os.path.exists(RUNS):
        try:
            return json.load(open(RUNS, encoding='utf-8')).get(provider)
        except ValueError:
            pass
    return None


def bc_balance(key):
    r = requests.get(BC_ACCOUNT, headers={'X-API-Key': key}, timeout=60)
    return float(r.json().get('credits_left', 0))


def fe_balance(key):
    r = requests.get(FE_CREDITS, headers={'Authorization': 'Bearer ' + key},
                     timeout=60)
    return float(r.json().get('balance', 0))


def poll(url, headers, done, limit=340, wait=20):
    for _ in range(limit):
        r = requests.get(url, headers=headers, timeout=90)
        data = r.json()
        if done(data):
            return data
        time.sleep(wait)
    return {}


def run_bc(key, rows, resume=False):
    h = {'X-API-Key': key}
    if resume:
        rid = recall('bettercontact')
        if not rid:
            return {'error': 'no saved bettercontact job to resume'}
        return poll('%s/%s' % (BC_RUN, rid), h,
                    lambda d: str(d.get('status', '')).lower()
                    in ('terminated', 'completed', 'done'))
    sent = requests.post(BC_RUN, json={
        'data': [{'first_name': r['first_name'], 'last_name': r['last_name'],
                  'company': r['restaurant'],
                  'custom_fields': {'row': str(i)}}
                 for i, r in enumerate(rows)],
        'enrich_email_address': False,
        'enrich_phone_number': True,
    }, headers=h, timeout=90).json()
    rid = sent.get('id')
    if not rid:
        return {'error': str(sent)[:300]}
    remember('bettercontact', rid)
    return poll('%s/%s' % (BC_RUN, rid), h,
                lambda d: str(d.get('status', '')).lower() in ('terminated', 'completed', 'done'))


def run_fe(key, rows, resume=False):
    h = {'Authorization': 'Bearer ' + key}
    if resume:
        eid = recall('fullenrich')
        if not eid:
            return {'error': 'no saved fullenrich job to resume'}
        return poll('%s/%s' % (FE_RUN, eid), h,
                    lambda d: str(d.get('status', '')).upper()
                    in ('FINISHED', 'COMPLETED', 'DONE'))
    sent = requests.post(FE_RUN, json={
        'name': 'pye-phone-probe',
        'data': [{'first_name': r['first_name'], 'last_name': r['last_name'],
                  'company_name': r['restaurant'],
                  'enrich_fields': ['contact.phones'],
                  'custom': {'row': str(i)}}
                 for i, r in enumerate(rows)],
    }, headers=h, timeout=90).json()
    eid = sent.get('enrichment_id')
    if not eid:
        return {'error': str(sent)[:300]}
    remember('fullenrich', eid)
    return poll('%s/%s' % (FE_RUN, eid), h,
                lambda d: str(d.get('status', '')).upper() in ('FINISHED', 'COMPLETED', 'DONE'))


def phones_in(blob):
    """Any string in the response that looks like a dialable number."""
    found = set()
    for m in re.finditer(r'\+?\d[\d\s().-]{8,19}\d', json.dumps(blob)):
        d = re.sub(r'\D', '', m.group(0))
        if len(d) in (10, 11) and d.lstrip('1')[:1] not in ('0', '1'):
            found.add(d)
    return sorted(found)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--yes', action='store_true', help='required before spending')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('-n', type=int, default=2, help='rows per provider')
    ap.add_argument('--spread', action='store_true',
                    help='sample across sequences instead of taking the top of the file')
    ap.add_argument('--seed', type=int, default=3)
    ap.add_argument('--resume', action='store_true',
                    help='poll the saved job instead of submitting a new one')
    ap.add_argument('--provider', choices=('both', 'bc', 'fe'), default='both',
                    help='bc charges only on a hit, so it can take more rows')
    a = ap.parse_args()

    e = env(ENRICH_ENV)
    bc, fe = e.get('BETTERCONTACT_API_KEY'), e.get('FULLENRICH_API_KEY')
    if not bc or not fe:
        sys.exit('missing a provider key in %s' % ENRICH_ENV)

    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r)]
    pool = [r for r in rows
            if not (r.get('phone') or '').strip()
            and usable_name(r.get('first_name'), r.get('last_name'))
            and (r.get('restaurant') or '').strip()]

    print('%d send-ready, %d with a usable name and no phone' % (len(rows), len(pool)))
    want = a.n * 2 if a.provider == 'both' else a.n
    if a.spread:
        # The first 25 rows of the pool were 23 Dunkin' franchisees, because
        # the file is ordered and D sits at the top. That measures a provider's
        # coverage of one brand, not of this list. Sampled per sequence in
        # proportion to the real mix instead, at a fixed seed so a rerun is the
        # same sample.
        by = collections.defaultdict(list)
        for r in pool:
            by[r['sequence'][:2].strip()].append(r)
        rng = random.Random(a.seed)
        pick = []
        for seq, group in sorted(by.items()):
            take = max(1, round(want * len(group) / len(pool)))
            rng.shuffle(group)
            pick += group[:take]
        rng.shuffle(pick)
        pick = pick[:want]
    else:
        pick = pool[:want]
    for r in pick:
        print('   %-16s %-16s %-30s %s'
              % (r['first_name'][:16], r['last_name'][:16],
                 r['restaurant'][:30], r['sequence'][:2]))

    if a.dry or not a.yes:
        print('\ndry run. nothing sent. re-run with --yes to spend.')
        return

    plan = []
    if a.provider in ('both', 'bc'):
        plan.append(('bettercontact', bc, bc_balance, run_bc, pick[:a.n]))
    if a.provider in ('both', 'fe'):
        plan.append(('fullenrich', fe, fe_balance, run_fe,
                     pick[a.n:a.n * 2] if a.provider == 'both' else pick[:a.n]))
    for label, key, bal, runner, rows_for in plan:
        before = bal(key)
        print('\n== %s ==\n  balance before   %.1f' % (label, before))
        out = runner(key, rows_for, resume=a.resume)
        after = bal(key)
        got = phones_in(out)
        print('  balance after    %.1f' % after)
        print('  SPENT            %.1f credits for %d rows  (%.1f per row)'
              % (before - after, len(rows_for),
                 (before - after) / max(len(rows_for), 1)))
        print('  phones returned  %d  %s' % (len(got), got[:4]))
        if out.get('error'):
            print('  API said: %s' % out['error'])
        with open(os.path.join(ROOT, 'build', 'phone_probe_%s.json' % label),
                  'w', encoding='utf-8') as f:
            json.dump(out, f, indent=2)


if __name__ == '__main__':
    main()
