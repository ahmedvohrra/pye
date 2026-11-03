"""Split build/metrics.json into the flat CSVs the dashboard attaches.

The dashboard reads tables of rows, one file per question, so the nested
JSON is pulled apart here rather than reshaped in the page. Run
dashboard_data.py first.

  python dashboard_csv.py
"""
import csv
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, '..', 'build')
SRC = os.path.join(BUILD, 'metrics.json')
OUT = os.path.join(BUILD, 'dashboard')


def write(name, cols, rows):
    path = os.path.join(OUT, name)
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    print('   %-22s %d rows' % (name, len(rows)))


def main():
    m = json.load(io.open(SRC, encoding='utf-8'))
    os.makedirs(OUT, exist_ok=True)
    t = m['totals']

    # The funnel, as stages of one thing rather than unrelated tiles. Opens
    # and clicks have no stage here because tracking is off in every
    # campaign: see the note in dashboard_data.py.
    write('funnel.csv', ['stage', 'people', 'share_of_reached'], [
        ['Emails sent', t['sent'], ''],
        ['People reached', t['reached'], 100.0],
        ['Finished all four touches', t['completed'],
         round(100.0 * t['completed'] / t['reached'], 2) if t['reached'] else 0],
        ['Replied, any kind', t['human'] + t['robot'],
         round(100.0 * (t['human'] + t['robot']) / t['reached'], 2)
         if t['reached'] else 0],
        ['Replied, a person', t['human'],
         round(100.0 * t['human'] / t['reached'], 2) if t['reached'] else 0],
        ['Bounced', t['bounced'],
         round(100.0 * t['bounced'] / t['reached'], 2) if t['reached'] else 0],
    ])

    write('campaigns.csv',
          ['campaign', 'sent', 'reached', 'human_replies', 'robot_replies',
           'bounced', 'finished', 'reply_rate'],
          [[c['name'], c['sent'], c['reached'], c['human'], c['robot'],
            c['bounced'], c['completed'], c['reply_rate']]
           for c in m['campaigns']])

    write('inbox_type.csv', ['who_we_wrote_to', 'contacted', 'replied',
                             'reply_rate'],
          [[i['kind'], i['contacted'], i['replied'], i['rate']]
           for i in m['inbox_type']])

    write('blocked.csv', ['reason', 'leads'],
          [[k, v] for k, v in m['list']['blocked']])

    # 'value' is read as text so the dry date can sit in the same column as
    # the counts. The page formats each row for what it is.
    r = m['runway']
    write('runway.csv', ['measure', 'value'], [
        ['Leads ready to send', m['list']['send_ready']],
        ['Emails still owed', r['owed_emails']],
        ['Emails a sending day', r['per_day']],
        ['Sending days left', r['sending_days_left']],
        ['Runs dry on', r['dry_on']],
        ['Contacts in the list', m['list']['total']],
    ])

    rp = m['replies']
    write('replies.csv', ['kind', 'replies'], [
        ['An autoresponder', rp['an_autoresponder']],
        ['A person said no', rp['said_no']],
        ['A person was interested', rp['interested']],
        ['Arrived since, not read yet', rp['not_yet_read']],
    ])

    print()
    print('dry on %s. bounce %.2f%%, reply %.2f%%'
          % (r['dry_on'], m['bounce_rate'], m['reply_rate']))
    print('-> %s' % OUT)


if __name__ == '__main__':
    main()
