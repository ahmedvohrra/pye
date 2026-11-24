"""Free inbox placement self-test (Ahmed, 2026-11-18).

Each of the 9 sending mailboxes sends the live SO touch 1 to Ahmed's own
Gmail, through Instantly's normal sending path, so we can see where it
lands: Primary, Promotions, Updates or Spam. One campaign per mailbox, so
each test email is tied to exactly one sender. The recipient is a plus
address (ahmedarkham+pt-<mailbox>@gmail.com), which lands in Ahmed's own
inbox and shows which mailbox sent it. No lead and no client is emailed.

  python pipeline/placement_selftest.py create     # make + activate 9 test campaigns
  python pipeline/placement_selftest.py status     # sent yet?
  python pipeline/placement_selftest.py delete     # remove them afterwards

Created ids are kept in build/placement_test.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402

STATE = os.path.join(HERE, '..', 'build', 'placement_test.json')
SOURCE = 'Pye SO-spoton-skytab no-name'
TO = 'ahmedarkham+pt-{tag}@gmail.com'
if '--to' in sys.argv:              # e.g. --to muhammad.ahmed6@jazz.com.pk
    _u, _d = sys.argv[sys.argv.index('--to') + 1].split('@')
    TO = _u + '+pt-{tag}@' + _d
STATE = STATE.replace('.json', '_%s.json' % (TO.split('+')[0] if 'gmail' in TO else TO.split('@')[1].split('.')[0])) if '--to' in sys.argv else STATE
VARS = {'POS': 'SkyTab', 'Restaurant': 'Test Kitchen',
        'Proof': '30 Burgers runs Pye in all seventeen of their restaurants.'}


def create():
    camps = paged('/api/v2/campaigns')
    src = next(c for c in camps if c['name'] == SOURCE)
    # every sending mailbox on the three cold domains, including any taken out
    # of campaigns (2026-11-21: pyekiosks.com), so its placement is tested too
    senders = sorted(a['email'] for a in paged('/api/v2/accounts')
                     if a['email'].lower().split('@')[1] in ('pyekiosks.com', 'trypye.com', 'getpye.com'))
    touch1 = src['sequences'][0]['steps'][0]
    step = {'type': 'email', 'delay': 0, 'variants': [touch1['variants'][0]]}
    sched = {'schedules': [{'name': 'any time', 'timing': {'from': '00:00', 'to': '23:59'},
                            'days': {str(i): True for i in range(7)},
                            'timezone': src['campaign_schedule']['schedules'][0]['timezone']}]}
    made = []
    for s in senders:
        tag = s.split('@')[0] + '-' + s.split('@')[1].split('.')[0]
        c = api('POST', '/api/v2/campaigns', {
            'name': 'ZZ placement test %s' % s, 'campaign_schedule': sched,
            'sequences': [{'steps': [step]}], 'email_list': [s], 'daily_limit': 5,
            'text_only': True, 'open_tracking': False, 'stop_on_reply': True})
        if '_error' in c:
            sys.exit('create failed for %s: %s' % (s, c))
        lead = api('POST', '/api/v2/leads', {'campaign': c['id'], 'email': TO.format(tag=tag),
                                             'company_name': VARS['Restaurant'],
                                             'custom_variables': VARS})
        if '_error' in lead:
            sys.exit('lead failed for %s: %s' % (s, lead))
        act = api('POST', '/api/v2/campaigns/%s/activate' % c['id'], {})
        made.append({'sender': s, 'to': TO.format(tag=tag), 'campaign': c['id'],
                     'activated': '_error' not in act})
        print('%-28s -> %s  %s' % (s, TO.format(tag=tag), 'active' if '_error' not in act else act))
    json.dump(made, open(STATE, 'w'), indent=1)


def status():
    for m in json.load(open(STATE)):
        r = api('GET', '/api/v2/emails', params={'eaccount': m['sender'], 'lead': m['to'], 'limit': 5})
        sent = [e for e in r.get('items', []) if e.get('ue_type') == 1]
        print('%-28s %s' % (m['sender'], ('SENT ' + sent[0].get('timestamp_email', '')) if sent else 'not yet'))


def delete():
    for m in json.load(open(STATE)):
        r = api('DELETE', '/api/v2/campaigns/%s' % m['campaign'])
        print(m['sender'], 'deleted' if '_error' not in r else r)


if __name__ == '__main__':
    {'create': create, 'status': status, 'delete': delete}[sys.argv[1]]()
