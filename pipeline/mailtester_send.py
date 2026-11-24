"""Send one live SO email to a mail-tester.com address (Ahmed, 2026-11-22).

mail-tester scores an email with SpamAssassin, which also checks the
domains in the body against SURBL/URIBL/Spamhaus: the filter family the
Instantly seed test does not cover. Free: 3 tests a day, one fresh address
per page load of mail-tester.com.

  python pipeline/mailtester_send.py create rodrigo@trypye.com=test-abc@srv1.mail-tester.com:1 ...
      (sender=address:touch, touch 1-3 of the SO no-name sequence)
  python pipeline/mailtester_send.py delete

Results: open https://www.mail-tester.com/<address part before @>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402

STATE = os.path.join(HERE, '..', 'build', 'mailtester.json')
SOURCE = 'Pye SO-spoton-skytab no-name'
VARS = {'POS': 'SkyTab', 'Restaurant': 'Test Kitchen',
        'Proof': '30 Burgers runs Pye in all seventeen of their restaurants.'}


def create(pairs):
    src = next(c for c in paged('/api/v2/campaigns') if c['name'] == SOURCE)
    steps = src['sequences'][0]['steps']
    sched = {'schedules': [{'name': 'any time', 'timing': {'from': '00:00', 'to': '23:59'},
                            'days': {str(i): True for i in range(7)},
                            'timezone': src['campaign_schedule']['schedules'][0]['timezone']}]}
    made = json.load(open(STATE)) if os.path.exists(STATE) else []
    for p in pairs:
        sender, rest = p.split('=')
        to, touch = rest.rsplit(':', 1)
        v = dict(steps[int(touch) - 1]['variants'][0])
        if not v.get('subject'):                      # follow-ups reply in thread; give it touch 1's subject
            v['subject'] = steps[0]['variants'][0]['subject']
        c = api('POST', '/api/v2/campaigns', {
            'name': 'ZZ mail-tester %s t%s' % (sender, touch), 'campaign_schedule': sched,
            'sequences': [{'steps': [{'type': 'email', 'delay': 0, 'variants': [v]}]}],
            'email_list': [sender], 'daily_limit': 5, 'text_only': True,
            'open_tracking': False, 'stop_on_reply': True})
        if '_error' in c:
            sys.exit('create failed for %s: %s' % (sender, c))
        lead = api('POST', '/api/v2/leads', {'campaign': c['id'], 'email': to, 'first_name': 'Sam',
                                             'company_name': VARS['Restaurant'], 'custom_variables': VARS})
        if '_error' in lead:
            sys.exit('lead failed: %s' % lead)
        act = api('POST', '/api/v2/campaigns/%s/activate' % c['id'], {})
        made.append({'sender': sender, 'to': to, 'touch': touch, 'campaign': c['id']})
        print('%-24s t%s -> %s  %s' % (sender, touch, to, 'active' if '_error' not in act else act))
        json.dump(made, open(STATE, 'w'), indent=1)


def delete():
    for m in json.load(open(STATE)):
        r = api('DELETE', '/api/v2/campaigns/%s' % m['campaign'])
        print(m['sender'], 'deleted' if '_error' not in r else r)
    os.remove(STATE)


if __name__ == '__main__':
    create(sys.argv[2:]) if sys.argv[1] == 'create' else delete()
