"""Instantly's own inbox placement test (Ahmed, 2026-11-21).

Sends the live SO touch 1 from our sending mailboxes to Instantly's seed
inboxes (Google Workspace, Outlook, personal Gmail, US) and reports
Inbox vs Spam per mailbox and provider. The plan includes 2 free one-time
tests; after that it is the paid add-on, so ask Ahmed first.

  python pipeline/instantly_placement.py create      # one-time test, all 9 mailboxes
  python pipeline/instantly_placement.py report      # results of the latest test
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402

STATE = os.path.join(HERE, '..', 'build', 'instantly_placement.json')
SOURCE = 'Pye SO-spoton-skytab no-name'
DOMAINS = ('pyekiosks.com', 'trypye.com', 'getpye.com')
VARS = {'POS': 'SkyTab', 'Restaurant': 'Test Kitchen',
        'Proof': '30 Burgers runs Pye in all seventeen of their restaurants.'}


def render(text):
    text = re.sub(r'\{\{(\w+)\}\}', lambda m: VARS.get(m.group(1), m.group(0)), text)
    # Instantly fills its own sender fields ({{sendingAccountFirstName}}) at send time
    left = [x for x in re.findall(r'\{\{[^}]+\}\}', text) if not x.startswith('{{sendingAccount')]
    if left:
        sys.exit('unfilled merge fields: %s' % left)
    return text


def create():
    src = next(c for c in paged('/api/v2/campaigns') if c['name'] == SOURCE)
    v = src['sequences'][0]['steps'][0]['variants'][0]
    senders = sorted(a['email'] for a in paged('/api/v2/accounts')
                     if a['email'].lower().split('@')[1] in DOMAINS)
    labels = api('GET', '/api/v2/inbox-placement-tests/email-service-provider-options')
    body = {'name': 'Pye placement %s' % ', '.join(DOMAINS), 'type': 1, 'sending_method': 1,
            'email_subject': render(v['subject']), 'email_body': render(v['body']),
            'emails': senders, 'recipients_labels': labels, 'text_only': True,
            'delivery_mode': 1,               # one by one, like a real campaign
            'run_immediately': True}
    r = api('POST', '/api/v2/inbox-placement-tests', body)
    if '_error' in r:
        sys.exit('create failed: %s' % r)
    json.dump({'id': r['id'], 'senders': senders}, open(STATE, 'w'), indent=1)
    print('test %s created, %d senders, providers: %s' % (
        r['id'], len(senders), ', '.join('%s %s' % (l['esp'], l['type']) for l in labels)))


def report():
    tid = json.load(open(STATE))['id']
    t = api('GET', '/api/v2/inbox-placement-tests/%s' % tid)
    print('status', t.get('status'), t.get('not_sending_status') or '')
    rows = paged('/api/v2/inbox-placement-analytics', {'test_id': tid})
    agg = {}
    for x in rows:
        k = (x.get('sender_email'), x.get('recipient_esp'), x.get('recipient_type'))
        a = agg.setdefault(k, {'inbox': 0, 'spam': 0, 'other': 0})
        a['spam' if x.get('is_spam') else 'inbox' if x.get('is_spam') is False else 'other'] += 1
    for k in sorted(agg, key=str):
        print('%-26s %-8s %-13s %s' % (k[0], k[1], k[2], agg[k]))
    if not rows:
        print('no results yet')


if __name__ == '__main__':
    {'create': create, 'report': report}[sys.argv[1]]()
