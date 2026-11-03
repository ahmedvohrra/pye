"""End-to-end test of the whole chain, using one address we control.

Everything else we check is static: the copy is right, the settings are right,
the merge fields are filled. None of that proves an email leaves the building,
arrives somewhere real, renders with the fields substituted, and that a reply
to it is noticed.

This sends ONE email from ONE mailbox to ONE address, using the real H copy so
the merge fields are genuinely exercised. Then a human replies to it and runs
  python test_send.py --check
which reports whether Instantly saw the reply, whether the sequence stopped,
and leaves you to confirm the Slack message landed.

What it proves, in order:

  1  a mailbox can actually send                   emails_sent_count
  2  it arrives, and the copy renders              read it in the inbox
  3  the merge fields substituted                  "Hi Ahmed" not "Hi {{Greet}}"
  4  a reply is detected                           reply_count
  5  the sequence stops on that reply              lead status
  6  the Slack notification fires                  #pye-replies

The campaign is named ZZ so it sorts away from the real ones, runs on its own
24/7 schedule, is capped at 5 a day, and holds exactly one lead.

  python test_send.py --to you@example.com      create, load and start
  python test_send.py --check                   read the result
  python test_send.py --clean                   delete it afterwards
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api, paged                         # noqa: E402
from instantly_setup import parse_template, to_html, DELAYS  # noqa: E402

NAME = 'ZZ end-to-end test'
TEMPLATE = os.path.join(HERE, '..', 'build', 'instantly',
                        'H-multi-location_named_template.txt')

# Realistic values so the rendered email is the real thing, not a stub.
LEAD = {
    'first_name': 'Ahmed',
    'last_name': 'Vohra',
    'company_name': 'Test Kitchen',
    'personalization': '',
    'custom_variables': {
        'Greet': 'Ahmed',
        'Restaurant': 'Test Kitchen',
        'Where': 'in Lahore and a few more',
        'Proof': '30 Burgers runs Pye in all seventeen of their restaurants.',
    },
}

# Any time, any day: a test that can only run Tue-Thu 08:00 is not a test.
SCHEDULE = {'schedules': [{
    'name': 'test, any time',
    'timing': {'from': '00:00', 'to': '23:59'},
    'days': {str(i): True for i in range(7)},
    'timezone': 'America/Detroit'}]}


def find():
    r = api('GET', '/api/v2/campaigns', None, {'limit': 100}) or {}
    for c in (r.get('items') or []):
        if c.get('name') == NAME:
            return c
    return None


def create(to_addr, mailbox):
    subject, steps = parse_template(TEMPLATE)
    body = {
        'name': NAME,
        'campaign_schedule': SCHEDULE,
        'email_list': [mailbox],
        'daily_limit': 5,
        'stop_on_reply': True,
        'stop_for_company': True,
        'open_tracking': False,
        'link_tracking': False,
        'text_only': True,
        'sequences': [{'steps': [
            # DELAYS is imported rather than written out again. This line used
            # to say `0 if i == 0 else 3`, its own copy of the real campaigns'
            # spacing, carrying the same off-by-one: a step's delay is the wait
            # AFTER it, so step 1 saying 0 sent touch 2 immediately. A test
            # that builds its sequence differently from production cannot
            # prove anything about production.
            {'type': 'email', 'delay': DELAYS[i] if i < len(DELAYS) else 0,
             'variants': [{'subject': subject if i == 0 else '',
                           'body': to_html(s)}]}
            for i, s in enumerate(steps)]}],
    }
    c = api('POST', '/api/v2/campaigns', body)
    if '_error' in c:
        sys.exit('could not create: %s' % c)
    print('campaign created: %s' % c['id'])

    lead = dict(LEAD, email=to_addr, campaign=c['id'])
    r = api('POST', '/api/v2/leads', lead)
    if '_error' in r:
        sys.exit('could not add lead: %s' % r)
    print('lead added: %s' % to_addr)

    r = api('POST', '/api/v2/campaigns/%s/activate' % c['id'], {})
    print('activate -> %s' % ('ok' if '_error' not in r else r))
    print('\nIt sends within a few minutes. Watch %s, then reply to it, then:'
          % to_addr)
    print('   python test_send.py --check')


def check():
    c = find()
    if not c:
        sys.exit('no test campaign; run with --to first')
    a = api('GET', '/api/v2/campaigns/analytics', None, {'id': c['id']})
    while isinstance(a, list) and a:
        a = a[0]
    sent = (a or {}).get('emails_sent_count', 0)
    replied = (a or {}).get('reply_count', 0)
    bounced = (a or {}).get('bounced_count', 0)

    print('  %-34s %s' % ('1. email sent', 'YES' if sent else 'not yet'))
    print('  %-34s %s' % ('2. bounced', 'YES - problem' if bounced else 'no'))
    print('  %-34s %s' % ('3. reply detected', 'YES' if replied else 'not yet'))
    print('  %-34s %s' % ('4. campaign stopped on reply',
                          'YES' if c.get('status') == 3 else
                          'no (status %s)' % c.get('status')))
    print('\n  5. Slack: check #pye-replies for a message about this reply.')
    print('     Instantly fires that on reply_received, and nothing in the')
    print('     API can confirm Slack received it. Read the channel.')
    if sent and replied:
        print('\nThe chain works: sent, delivered, replied, detected.')
    elif sent:
        print('\nSent but no reply seen yet. Reply from the inbox and re-run.')
    else:
        print('\nNothing sent yet. Give it a few minutes and re-run.')


def clean():
    c = find()
    if not c:
        print('nothing to clean')
        return
    r = api('DELETE', '/api/v2/campaigns/%s' % c['id'])
    print('deleted %s -> %s' % (NAME, 'ok' if '_error' not in r else r))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--to', help='the address to send the test to')
    ap.add_argument('--mailbox', default='littrell@getpye.com')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--clean', action='store_true')
    a = ap.parse_args()
    if a.clean:
        return clean()
    if a.check:
        return check()
    if not a.to:
        ap.error('--to is required (an address you can read and reply from)')
    if find():
        sys.exit('a test campaign already exists; --clean it first')
    create(a.to, a.mailbox)


if __name__ == '__main__':
    main()
