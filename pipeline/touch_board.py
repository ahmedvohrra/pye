"""How many emails are still owed, broken down by touch.

Instantly puts nothing on the lead object saying which step it has reached,
so counting touches per lead one at a time means one API call per lead and
1,245 of them. /api/v2/campaigns/analytics/steps answers the same question
in one call per campaign: how many were sent at each step.

Its `step` is zero indexed, so step "0" is touch 1. A lead that has had
touch 1 but not touch 2 is simply inside the gap between the two columns.

Owed per touch is leads in the campaign minus sent at that step, which
counts the leads that stopped early (replied, bounced, unsubscribed) as
though they still owe mail. They do not, so the figure is an upper bound
and the summary says so rather than pretending otherwise.
"""
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api                                # noqa: E402

MAILBOXES, PER_MAILBOX = 9, 30


def main():
    cs = (api('GET', '/api/v2/campaigns', None, params={'limit': 100},
              timeout=45) or {}).get('items') or []
    an = api('GET', '/api/v2/campaigns/analytics', None,
             params={'limit': 100}, timeout=60) or []
    stats = {a['campaign_id']: a for a in an}

    print('%-34s %6s  %s' % ('campaign', 'leads',
                             '  '.join('t%d sent/left' % i
                                       for i in (1, 2, 3, 4))))
    print('-' * 100)
    tot_leads = 0
    sent = [0, 0, 0, 0]
    left = [0, 0, 0, 0]
    done = [0, 0, 0, 0]          # stopped early: replied, bounced, etc

    for c in sorted(cs, key=lambda x: x['name']):
        st = api('GET', '/api/v2/campaigns/analytics/steps', None,
                 params={'campaign_id': c['id']}, timeout=45) or []
        per = {}
        for row in st:
            if row.get('step') is None:
                continue
            per[int(row['step'])] = per.get(int(row['step']), 0) + (row.get('sent') or 0)
        a = stats.get(c['id'], {})
        n = a.get('leads_count') or 0
        stopped = ((a.get('reply_count_unique') or 0)
                   + (a.get('reply_count_automatic_unique') or 0)
                   + (a.get('bounced_count') or 0)
                   + (a.get('unsubscribed_count') or 0))
        tot_leads += n
        cells = []
        for i in range(4):
            s = per.get(i, 0)
            l = max(0, n - s)
            sent[i] += s
            left[i] += l
            done[i] += stopped
            cells.append('%4d/%-5d' % (s, l))
        print('%-34s %6d  %s' % (c['name'][:34], n, '  '.join(cells)))

    print('-' * 100)
    print('%-34s %6d  %s' % ('TOTAL', tot_leads,
                             '  '.join('%4d/%-5d' % (sent[i], left[i])
                                       for i in range(4))))
    print()
    print('sent so far          %d' % sum(sent))
    print('still owed (upper)   %d' % sum(left))
    per_day = MAILBOXES * PER_MAILBOX
    print('capacity             %d/day over Mon-Thu' % per_day)
    print('sending days left    %.0f' % (sum(left) / float(per_day)))
    print()
    print('"left" counts every lead that has not had that touch, including')
    print('the ones that replied or bounced and will never get it, so the')
    print('real number owed is lower.')


if __name__ == '__main__':
    main()
