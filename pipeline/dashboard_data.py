"""The numbers behind the performance dashboard, as one JSON file.

Open and click rates are absent on purpose. Tracking is off in every
campaign and the mail goes out text_only, which is a large part of why the
bounce rate is under 1% and nothing has landed in spam. An open pixel would
buy a soft number and charge the thing the number is measuring, so this
reports what the sender can actually see: sends, contacts, replies split
into human and robot, bounces and completions.

One API call for the campaign analytics. Everything else is read off
master_with_copy.csv and the cached per-campaign lead lists in
build/instantly_state.json, because paging every campaign's leads live
takes about nine minutes.

  python dashboard_data.py -o ../build/metrics.json
"""
import argparse
import collections
import csv
import datetime
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import api                                # noqa: E402
from sendable import sendable                                # noqa: E402

MASTER = os.path.join(ROOT, 'master_with_copy.csv')
CACHE = os.path.join(ROOT, 'build', 'instantly_state.json')
# Instantly's own human/robot split is not usable: reply_count_unique minus
# reply_count_automatic_unique came to 3 across the whole account on
# 2026-10-28, when fourteen named people had in fact written back. Its
# classifier files a signed refusal from a VP as automatic. data/replies.csv
# is the reply list read and labelled by hand, so the page uses that and
# says how many replies arrived after the labelling.
REPLIES = os.path.join(ROOT, 'data', 'replies.csv')

# Nine mailboxes at thirty a day is the real ceiling, not the campaign
# daily_limit of 180, which no campaign ever reaches.
MAILBOXES, PER_MAILBOX = 9, 30
SEND_DAYS = (0, 1, 2, 3)            # Mon-Thu, matching every campaign

# Addresses with no person behind them. The gap between how these reply and
# how named owners reply is the single most useful number on the page, so it
# is measured here rather than asserted.
ROLE = ('info', 'contact', 'hello', 'catering', 'orders', 'office', 'admin',
        'sales', 'support', 'help', 'eat', 'order', 'events', 'manager',
        'management', 'mail', 'team', 'general', 'inquiries', 'reservations',
        'marketing', 'hr', 'jobs', 'careers', 'franchise', 'corp', 'retail',
        'ship', 'apporders', 'cateringdirector')


def call(method, path, body=None, params=None, tries=6):
    for i in range(tries):
        try:
            return api(method, path, body, params=params, timeout=40)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(5)


def is_named(row):
    """Whether a real person sits behind this address, as far as we can tell."""
    if (row.get('first_name') or '').strip():
        return True
    local = (row.get('email') or '').split('@')[0].lower()
    return not any(local == r or local.startswith(r) for r in ROLE)


def runs_dry(n_emails, per_day, start):
    """Sending days still owed, and the date they run out. Fri-Sun do not count."""
    if not per_day or n_emails <= 0:
        return 0, start
    days = -(-n_emails // per_day)
    d, left = start, days
    while left > 0:
        d += datetime.timedelta(days=1)
        if d.weekday() in SEND_DAYS:
            left -= 1
    return days, d


def refresh_cache():
    """Re-page every campaign's contacted and replied lists.

    The named-versus-shared split is the one figure that needs per-lead
    state, and there is no endpoint that aggregates it, so it comes from
    paging each campaign. That takes about nine minutes, which is why it is
    cached and not done on every run of this script.
    """
    cs = (call('GET', '/api/v2/campaigns', params={'limit': 100})
          or {}).get('items') or []

    def pull(f):
        out = []
        for c in cs:
            start = None
            while True:
                body = {'campaign': c['id'], 'limit': 100, 'filter': f}
                if start:
                    body['starting_after'] = start
                r = call('POST', '/api/v2/leads/list', body)
                items = r.get('items') or []
                out += [(x.get('email') or '').lower() for x in items]
                start = r.get('next_starting_after')
                if not start or not items:
                    break
        return sorted(set(out))

    d = {'when': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
         'completed': pull('FILTER_VAL_COMPLETED'),
         'replied': pull('FILTER_VAL_REPLIED'),
         'contacted': pull('FILTER_VAL_CONTACTED')}
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with io.open(CACHE, 'w', encoding='utf-8') as f:
        json.dump(d, f)
    print('cache rebuilt: %d contacted, %d replied, %d completed'
          % (len(d['contacted']), len(d['replied']), len(d['completed'])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', default=os.path.join(ROOT, 'build', 'metrics.json'))
    ap.add_argument('--refresh-cache', action='store_true',
                    help='re-page every campaign first (slow, about 9 minutes)')
    args = ap.parse_args()

    if args.refresh_cache:
        refresh_cache()

    an = call('GET', '/api/v2/campaigns/analytics') or []
    if isinstance(an, dict):
        an = an.get('items') or []

    camps, tot = [], collections.Counter()
    for c in an:
        sent = int(c.get('emails_sent_count') or 0)
        if not sent:
            continue
        uniq = int(c.get('reply_count_unique') or 0)
        robot = int(c.get('reply_count_automatic_unique') or 0)
        reached = int(c.get('new_leads_contacted_count') or 0)
        row = {'name': (c.get('campaign_name') or c.get('name') or '?'
                        ).replace('Pye ', ''),
               'sent': sent,
               'reached': reached,
               'human': max(0, uniq - robot),
               'robot': robot,
               'bounced': int(c.get('bounced_count') or 0),
               'completed': int(c.get('completed_count') or 0)}
        row['reply_rate'] = (round(100.0 * row['human'] / reached, 2)
                             if reached else 0.0)
        camps.append(row)
        for k in ('sent', 'reached', 'human', 'robot', 'bounced', 'completed'):
            tot[k] += row[k]
    camps.sort(key=lambda r: -r['sent'])

    rows = list(csv.DictReader(io.open(MASTER, encoding='utf-8-sig')))
    ready = [r for r in rows if sendable(r)]

    # Why everyone else is not going out, biggest reason first. 'not verified'
    # is a note on a row, not a block, so it never counts as the reason.
    blocked = collections.Counter()
    for r in rows:
        if sendable(r):
            continue
        parts = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
                 if x.strip() and x.strip() != 'not verified']
        if parts:
            blocked[parts[0]] += 1

    inbox = []
    if os.path.exists(CACHE):
        st = json.load(io.open(CACHE, encoding='utf-8'))
        was_sent = set(st.get('contacted') or [])
        did_reply = set(st.get('replied') or [])
        buckets = {'A named person': [0, 0], 'A shared inbox': [0, 0]}
        for r in rows:
            e = (r.get('email') or '').strip().lower()
            if e not in was_sent:
                continue
            b = buckets['A named person' if is_named(r) else 'A shared inbox']
            b[0] += 1
            if e in did_reply:
                b[1] += 1
        inbox = [{'kind': k, 'contacted': v[0], 'replied': v[1],
                  'rate': round(100.0 * v[1] / v[0], 2) if v[0] else 0.0}
                 for k, v in buckets.items()]
        inbox.sort(key=lambda x: -x['rate'])

    # Every send-ready lead owes four touches, but 1,010 of them are already
    # partway through, so what is left is the whole bill minus what has gone
    # out. Counting the bill alone put the dry date three weeks too late.
    owed_total = len(ready) * 4
    owed = max(0, owed_total - tot['sent'])
    per_day = MAILBOXES * PER_MAILBOX
    days, dry = runs_dry(owed, per_day, datetime.date.today())

    # Replies, labelled by hand. Anything that has come in since is counted
    # but not yet filed either way, and the page says so rather than
    # quietly folding it into one bucket.
    lab = collections.Counter()
    if os.path.exists(REPLIES):
        for r in csv.DictReader(io.open(REPLIES, encoding='utf-8-sig')):
            lab[(r.get('decision') or '').strip().upper()] += 1
    labelled = sum(lab.values())
    all_replies = len(set(json.load(io.open(CACHE, encoding='utf-8')).get(
        'replied') or [])) if os.path.exists(CACHE) else labelled
    replies = {'total': all_replies,
               'a_person': lab['HUMAN'] + lab['NO'],
               'an_autoresponder': lab['AUTO'],
               'interested': lab['HUMAN'],
               'said_no': lab['NO'],
               'not_yet_read': max(0, all_replies - labelled)}

    out = {'generated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
           'open_tracking': False,
           'totals': dict(tot),
           'bounce_rate': (round(100.0 * tot['bounced'] / tot['sent'], 2)
                           if tot['sent'] else 0.0),
           'reply_rate': (round(100.0 * replies['a_person'] / tot['reached'], 2)
                          if tot['reached'] else 0.0),
           'replies': replies,
           'campaigns': camps,
           'inbox_type': inbox,
           'list': {'total': len(rows), 'send_ready': len(ready),
                    'blocked': blocked.most_common(12)},
           'runway': {'owed_emails': owed, 'owed_total': owed_total,
                      'per_day': per_day,
                      'sending_days_left': days, 'dry_on': dry.isoformat(),
                      'mailboxes': MAILBOXES, 'per_mailbox': PER_MAILBOX}}

    os.makedirs(os.path.dirname(args.o), exist_ok=True)
    with io.open(args.o, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)

    print('%d campaigns, %d sent, %d human replies -> %s'
          % (len(camps), tot['sent'], tot['human'], args.o))
    for c in camps:
        print('   %-26s sent %-5d reached %-5d human %-3d %5.2f%%'
              % (c['name'][:26], c['sent'], c['reached'], c['human'],
                 c['reply_rate']))
    print()
    for i in inbox:
        print('   %-15s contacted %-5d replied %-4d %5.2f%%'
              % (i['kind'], i['contacted'], i['replied'], i['rate']))
    print()
    print('   replies %d: %d a person (%d interested, %d no), %d robot, '
          '%d unread' % (replies['total'], replies['a_person'],
                         replies['interested'], replies['said_no'],
                         replies['an_autoresponder'], replies['not_yet_read']))
    print('   bounce %.2f%%, reply %.2f%%' % (out['bounce_rate'],
                                              out['reply_rate']))
    print('   send-ready %d owes %d, %d already sent, %d left, dry %s (%d days)'
          % (len(ready), owed_total, tot['sent'], owed, dry.isoformat(), days))


if __name__ == '__main__':
    main()
