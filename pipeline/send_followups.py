"""Send the four approved follow-ups, each at 10:00 in the lead's own time.

The four people who showed real interest were last written to on 27 October.
Ahmed approved these exact words on 2 November and asked for them to land at
10:00 local, which is 20:00 Pakistan time for the Eastern one and 21:00 for
the three in Central. Instantly has no scheduled send, in the API or the
unibox, so the timing is done here: a scheduled task fires this script.

Nothing is composed at run time. The text below is what was approved, word
for word, and the script will not send anything that is not in it.

  python send_followups.py --list
  python send_followups.py manny --dry-run
  python send_followups.py manny --send
  python send_followups.py margies luxe runizee --send
"""
import argparse
import datetime
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api                                # noqa: E402

LOG = os.path.join(HERE, '..', 'build', 'followups-sent.log')

# reply_to_uuid is the last message in each thread, read from the unibox on
# 2 November. Replying to it keeps the follow-up in the same thread rather
# than starting a new one the lead has no context for.
MESSAGES = {
    'manny': {
        'to': 'info@mannyandolgas.com',
        'who': "Manny & Olga's Pizza, Silver Spring MD",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: Re: your HungerRush setup',
        'reply_to_uuid': '01a17e25-24ed-755e-9d18-d9d39e65b49a',
        'text': (
            "I haven't given you a straight answer on cost, so here it is. "
            "The hardware is free. What it costs after that depends on your "
            "setup, which is why it's a call rather than a guess in an "
            "email.\n\n"
            "Does this seem like something worth exploring?"),
    },
    'margies': {
        'to': 'jstehling@mamamargies.com',
        'who': "Jonathan Stehling, Mama Margie's, Schertz TX",
        'zone': 'US Central',
        'eaccount': 'rodrigo@getpye.com',
        'subject': 'Re: your Toast setup',
        'reply_to_uuid': '01a17e3d-cb9f-7957-bed0-4a5c58dafa50',
        'text': (
            "Hi Jonathan,\n\n"
            "I asked whether your kiosks take cash and didn't hear back. "
            "That's the one thing ours does differently: it takes notes and "
            "gives change, so cash customers don't end up back at the "
            "counter.\n\n"
            "If yours doesn't handle cash, a kiosk with no hardware cost "
            "will be a perfect upgrade."),
    },
    'luxe': {
        'to': 'lawonda@luxedaqs.com',
        'who': 'Kay Williams, Luxe Daqs, Angleton TX',
        'zone': 'US Central',
        'eaccount': 'jegil@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a17e2d-b006-75f2-a2b7-bb92753e085f',
        'text': (
            "Hi Kay,\n\n"
            "Your drive-thru and your late hours both need staff at the same "
            "time. The kiosk covers the counter so your crew can stay on the "
            "window, and there's no upfront hardware cost.\n\n"
            "Does this seem like something worth exploring?"),
    },
    'runizee': {
        'to': 'runizeelinvestment@gmail.com',
        'who': "Runizee, new Dunkin', Alabama",
        'zone': 'US Central',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your new location',
        'reply_to_uuid': '01a17e27-a8a0-784c-be80-020e560307c6',
        'text': (
            "At a Dunkin' most of the day lands in the morning rush. That's "
            "the window where a second place to order actually changes "
            "something, and it's what the kiosk (with no hardware cost) is "
            "there for.\n\n"
            "The Dunkin' at Meadowlands Racetrack runs one through exactly "
            "that window.\n\n"
            "Does this seem like something worth exploring?"),
    },
}


def already_sent(key):
    """One send per person, whatever happens to the schedule.

    A scheduled task that fires twice, or a retry after a timeout that in
    fact succeeded, would otherwise mail the same person the same words
    again. The log is the record; if it is missing the send is allowed.
    """
    if not os.path.exists(LOG):
        return False
    for line in io.open(LOG, encoding='utf-8'):
        if line.split('\t')[0:2][-1:] == [key]:
            return True
        parts = line.rstrip('\n').split('\t')
        if len(parts) > 1 and parts[1] == key and 'SENT' in line:
            return True
    return False


def note(key, m, result):
    with io.open(LOG, 'a', encoding='utf-8') as f:
        f.write('%s\t%s\t%s\t%s\t%s\n' % (
            datetime.datetime.now(datetime.timezone.utc).isoformat()[:19],
            key, 'SENT' if result is True else 'FAILED', m['to'],
            '' if result is True else json.dumps(result)[:200]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*', help='manny margies luxe runizee')
    ap.add_argument('--send', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()

    if a.list or not a.names:
        for k, m in MESSAGES.items():
            print('%-9s %-28s %-11s sent=%s'
                  % (k, m['to'], m['zone'], already_sent(k)))
        return

    for k in a.names:
        m = MESSAGES.get(k)
        if not m:
            print('unknown: %s' % k)
            continue
        print('=' * 72)
        print('%s  ->  %s' % (k, m['who']))
        print('from %s   subject %r' % (m['eaccount'], m['subject']))
        print()
        print(m['text'])
        print()
        if already_sent(k):
            print('ALREADY SENT, skipping.')
            continue
        if not a.send or a.dry_run:
            print('(dry run, nothing sent)')
            continue
        r = api('POST', '/api/v2/emails/reply', {
            'reply_to_uuid': m['reply_to_uuid'],
            'eaccount': m['eaccount'],
            'subject': m['subject'],
            'body': {'text': m['text'],
                     'html': m['text'].replace('\n', '<br>')},
        })
        bad = isinstance(r, dict) and r.get('_error')
        note(k, m, r if bad else True)
        print('FAILED: %s' % json.dumps(r)[:300] if bad else 'sent.')


if __name__ == '__main__':
    main()
