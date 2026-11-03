"""One command that answers "is this safe to send", and shows its working.

Every other script here checks one thing. This runs the whole board before a
launch and prints a pass or a fail per item, so the answer is read rather than
remembered. Each check exists because something in this project went wrong in
exactly that way:

  empty campaign bodies      12 campaigns, correct subjects, no words at all
  stale export               139 addresses that had already been suppressed
  blank merge field          "your  setup" with the vendor missing
  unresolved merge field     "{where}" rendered literally into 405 rows
  dead booking link          a positive reply with nowhere to go
  tracking left on           an open pixel on a 5-week-old domain
  mailbox limits             campaigns say 180/day, mailboxes cap at 30

Nothing here changes anything.

  python launch_check.py
  python launch_check.py --local      skip the Instantly and link calls
"""
import argparse
import collections
import csv
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402


TEMPLATES = os.path.join(ROOT, 'build', 'instantly')
MASTER = os.path.join(ROOT, 'master_with_copy.csv')
BODY = ('touch1_body', 'touch2_body', 'touch3_body', 'touch4_body')
INSTANTLY_OWN = {'sendingAccountFirstName', 'sendingAccountName',
                 'sendingAccountEmail'}
# NewLocation is allowed to be blank: "a new Dunkin' in Virginia" and "a new
# Dunkin'" both read correctly, so a missing state drops the clause instead of
# leaving a hole in the sentence. This check read every column as required and
# so failed on correct Cold Stone rows, which carry no state at all. Keep this
# in step with OPTIONAL in export_instantly.py, which cannot be imported here
# because it is a script and re-runs the export on import.
OPTIONAL = {'NewLocation'}
LANDING = 'lp.mypyepos.com'
BOOKING = 'meetings.hubspot.com'

RESULTS = []


def ok(label, passed, detail=''):
    RESULTS.append((label, passed, detail))
    print('  %s %-46s %s' % ('PASS' if passed else 'FAIL', label[:46], detail))
    return passed


def rows():
    return [r for r in csv.DictReader(open(MASTER, encoding='utf-8-sig'))
            if sendable(r)]


# ------------------------------------------------------------------ local
def local_checks():
    print('\nTHE BUILD')
    rs = rows()
    ok('send list is not empty', bool(rs), '%d rows' % len(rs))

    # every address is unique and syntactically real
    seen = collections.Counter(r['email'].lower() for r in rs)
    ok('no duplicate address', max(seen.values()) == 1 if seen else True)
    bad = [r for r in rs if not re.fullmatch(
        r'[^@\s]+@[^@\s.]+(\.[^@\s.]+)+', r.get('email') or '')]
    ok('every address is syntactically valid', not bad,
       '' if not bad else bad[0]['email'])

    # invisible characters, which read as normal everywhere
    invis = re.compile(r'[​‌‍⁠﻿\xa0­]')
    bad = [r for r in rs if invis.search(r['email'])]
    ok('no invisible character in an address', not bad)

    # copy is filled in
    unresolved = [r for r in rs if re.search(r'(?<!\{)\{\w+\}(?!\})',
                  ' '.join(r.get(k, '') for k in BODY))]
    ok('no unresolved merge field', not unresolved)
    blankish = [r for r in rs if re.search(r'\s{2,}(at|setup|orders|ordering)\b',
                ' '.join(r.get(k, '') for k in BODY))]
    ok('no blank left by a missing field', not blankish,
       '' if not blankish else blankish[0]['email'])
    placeholder = [r for r in rs if re.search(r'\[PRICE\]|\[TK\]|\[X\]|\bTBD\b',
                   ' '.join(r.get(k, '') for k in BODY))]
    ok('no placeholder left in the copy', not placeholder)
    greet = [r for r in rs if re.search(r'\bHi\s*,', r.get('touch1_body', ''))]
    ok('no empty greeting', not greet)

    # CAN-SPAM, in every single touch
    miss = [r for r in rs if any(
        # The opt-out line was "Reply 'no thanks' and I won't write again."
        # and is now "Not for you? Reply and I'll stop." This looked for the
        # old wording and had been failing on correct copy ever since, which
        # is worse than not checking: a check that always fails gets ignored.
        'Hoover AL' not in (r.get(k) or '')
        or "Reply and I'll stop" not in (r.get(k) or '')
        for k in BODY)]
    ok('postal address and opt-out in all 4 touches', not miss)

    # links: touch 3 only, never touch 1
    t1 = [r for r in rs if LANDING in (r.get('touch1_body') or '')
          or BOOKING in (r.get('touch1_body') or '')]
    ok('no link in touch 1', not t1)
    t3 = [r for r in rs if BOOKING not in (r.get('touch3_body') or '')]
    ok('booking link in touch 3 of every row', not t3)

    # the scarcity line appears once, not on every touch
    many = [r for r in rs if sum(
        (r.get(k) or '').count('limited number of free kiosks') for k in BODY) > 1]
    ok('scarcity line appears once per sequence', not many)

    # signature resolves per sender rather than naming one person
    sig = [r for r in rs if '{{sendingAccountFirstName}}' not in (r.get('touch1_body') or '')]
    ok('signature is the per-sender variable', not sig)

    print('\nTHE EXPORT')
    files = sorted(glob.glob(os.path.join(TEMPLATES, '*_leads.csv')))
    ok('export files exist', len(files) >= 2, '%d campaigns' % len(files))

    exported, total = set(), 0
    broken = []
    for lf in files:
        tf = lf.replace('_leads.csv', '_template.txt')
        rs2 = list(csv.DictReader(open(lf, encoding='utf-8-sig')))
        total += len(rs2)
        for r in rs2:
            exported.add((r.get('Email') or '').strip().lower())
        used = {m.strip('{}') for m in re.findall(
            r'\{\{[A-Za-z_]+\}\}', open(tf, encoding='utf-8').read())}
        used -= INSTANTLY_OWN
        have = set(rs2[0].keys()) if rs2 else set()
        if used - have:
            broken.append('%s missing %s' % (os.path.basename(lf), used - have))
        for c in (used & have) - OPTIONAL:
            if any(not (r.get(c) or '').strip() for r in rs2):
                broken.append('%s has empty %s' % (os.path.basename(lf), c))
    ok('every merge field is supplied and filled', not broken,
       '' if not broken else broken[0])
    ok('export matches the send list exactly',
       exported == {r['email'].lower() for r in rs},
       '%d exported, %d send-ready' % (total, len(rs)))

    # nothing suppressed is in the export
    leaked = [r['email'] for r in csv.DictReader(
        open(MASTER, encoding='utf-8-sig'))
        if not sendable(r) and r['email'].lower() in exported]
    ok('no suppressed address in the export', not leaked,
       '' if not leaked else '%d leaked e.g. %s' % (len(leaked), leaked[0]))


# ----------------------------------------------------------------- remote
def remote_checks():
    import instantly_api as A
    import copy_check as C

    print('\nTHE MAILBOXES')
    accs = A.paged('/api/v2/accounts')
    ok('all mailboxes connected', len(accs) == 9, '%d found' % len(accs))
    cold = [a['email'] for a in accs if (a.get('stat_warmup_score') or 0) < 90]
    ok('all mailboxes warmed', not cold, '' if not cold else str(cold[:2]))
    down = [a['email'] for a in accs if a.get('status') != 1]
    ok('all mailboxes active', not down, '' if not down else str(down[:2]))
    cap = sum(a.get('daily_limit') or 0 for a in accs)
    ok('daily capacity is known', cap > 0, '%d emails/day across %d mailboxes'
       % (cap, len(accs)))

    print('\nTHE CAMPAIGNS')
    r = A.api('GET', '/api/v2/campaigns', None, {'limit': 100}) or {}
    camps = r.get('items') or []
    ok('campaign count matches the export', len(camps) == len(
        glob.glob(os.path.join(TEMPLATES, '*_leads.csv'))),
        '%d live' % len(camps))

    bad = [c['name'] for c in camps
           if not c.get('stop_on_reply') or not c.get('stop_for_company')]
    ok('every campaign stops on reply', not bad, '' if not bad else str(bad[:2]))
    bad = [c['name'] for c in camps if c.get('open_tracking') or c.get('link_tracking')]
    ok('tracking pixels off everywhere', not bad, '' if not bad else str(bad[:2]))
    bad = [c['name'] for c in camps if not c.get('text_only')]
    ok('plain text, no HTML wrapper', not bad, '' if not bad else str(bad[:2]))

    days = set()
    for c in camps:
        for s in ((c.get('campaign_schedule') or {}).get('schedules') or []):
            days |= {k for k, v in (s.get('days') or {}).items() if v}
    ok('sends on the agreed days only', days == {'2', '3', '4'},
       'days %s (0=Sun)' % sorted(days))

    live = sum(1 for c in camps if c.get('status') not in (0, '0'))
    ok('nothing is live yet', live == 0, '%d activated' % live)

    print('\nCOPY IN INSTANTLY vs COPY WE BUILT')
    problems = C.check_remote()
    ok('every campaign matches the build', problems == 0)


def link_checks():
    import requests
    print('\nTHE LINKS')
    for name, url in (('landing page', 'https://lp.mypyepos.com/quick-service-restaurant/'),
                      ('booking link', 'https://meetings.hubspot.com/jegil')):
        try:
            resp = requests.get(url, timeout=30,
                                headers={'User-Agent': 'Mozilla/5.0'})
            ok('%s resolves' % name, resp.status_code < 400,
               'HTTP %d' % resp.status_code)
        except Exception as e:
            ok('%s resolves' % name, False, type(e).__name__)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--local', action='store_true', help='skip network checks')
    a = ap.parse_args()

    print('=' * 68)
    print('LAUNCH CHECK')
    print('=' * 68)
    local_checks()
    if not a.local:
        link_checks()
        remote_checks()

    bad = [l for l, p, _ in RESULTS if not p]
    print('\n' + '=' * 68)
    if bad:
        print('%d of %d checks FAILED:' % (len(bad), len(RESULTS)))
        for l in bad:
            print('   %s' % l)
        sys.exit(1)
    print('all %d checks passed.' % len(RESULTS))


if __name__ == '__main__':
    main()
