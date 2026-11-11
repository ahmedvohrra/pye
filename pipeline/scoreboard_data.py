"""The numbers behind Jegil's campaign scoreboard (a claude.ai Artifact).

Reads only: build/metrics.json (run dashboard_data.py first, one read-only
Instantly call), master_with_copy.csv through sendable(), data/replies.csv for
meetings, and the UK and Canada counts in COUNTRY_EXTRA below, which come from
the UK and Canada extraction sessions until those leads live in the master.

Writes four small CSVs to build/scoreboard/. Upload them to the Artifact to
refresh the page (see docs/SCOREBOARD.md).

  python pipeline/dashboard_data.py -o build/metrics.json
  python pipeline/scoreboard_data.py
"""
import csv
import datetime
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                  # noqa: E402

OUT = os.path.join(ROOT, 'build', 'scoreboard')

SOURCE_NAMES = {
    'our_scrape': 'Restaurant websites we scanned',
    'littrell': "Jegil's purchased list",
    'osm_discovery': 'OpenStreetMap restaurants',
    'fdd': 'Franchise filings (FDD)',
    'leads_finder': 'Leads finder',
    'pos_directory': 'POS online-ordering directories',
    'liquor_licence': 'New liquor licences',
    'referral': 'Referrals',
}

# Counts kept outside the master. Update by hand from the extraction sessions.
#   country, found, verified, added to campaigns, note
COUNTRY_EXTRA = [
    # verified = ICP-pass leads whose email verified ok (catch-alls excluded)
    ('UK', 675, 188, 154,
     'Companies House plus council and hygiene data. Pilot started.'),
    ('Canada', 267, 156, 279,
     'City licence data (Vancouver, Toronto, Calgary, Edmonton, Victoria and '
     'more). CASL-clean, each email saved with the page it came from. '
     'Campaign count includes later licence scans.'),
]


def country_of_campaign(name):
    return 'UK' if name.upper().startswith('UK') else 'US'


def write(name, cols, rows):
    os.makedirs(OUT, exist_ok=True)
    with io.open(os.path.join(OUT, name), 'w', encoding='utf-8',
                 newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    print('   %-16s %d rows' % (name, len(rows)))


def main():
    m = json.load(io.open(os.path.join(ROOT, 'build', 'metrics.json'),
                          encoding='utf-8'))
    master = list(csv.DictReader(io.open(
        os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8')))
    replies = list(csv.DictReader(io.open(
        os.path.join(ROOT, 'data', 'replies.csv'), encoding='utf-8')))
    meetings = sum(1 for r in replies
                   if 'MEETING BOOKED' in (r.get('text') or '').upper())

    t, rp, rw = m['totals'], m['replies'], m['runway']
    as_of = m.get('generated_at', '')[:10]
    write('totals.csv',
          ['as_of', 'emails_sent', 'people_reached', 'people_replied',
           'interested', 'said_no', 'not_yet_read', 'auto_replies',
           'meetings', 'bounced', 'bounce_rate', 'finished_all_touches',
           'send_ready', 'emails_owed', 'runs_dry_on'],
          [[as_of, t['sent'], t['reached'], rp['a_person'], rp['interested'],
            rp['said_no'], rp['not_yet_read'], rp['an_autoresponder'],
            meetings, t['bounced'], m['bounce_rate'], t['completed'],
            m['list']['send_ready'], rw['owed_emails'], rw['dry_on']]])

    camps = sorted(m['campaigns'], key=lambda c: -c['sent'])
    write('campaigns.csv',
          ['campaign', 'country', 'sent', 'reached', 'people_replied',
           'auto_replies', 'bounced', 'finished'],
          [[c['name'], country_of_campaign(c['name']), c['sent'],
            c['reached'], c['human'], c['robot'], c['bounced'],
            c['completed']] for c in camps if c['sent'] > 1])

    found, ready = {}, {}
    for r in master:
        k = r.get('source') or 'other'
        found[k] = found.get(k, 0) + 1
        if sendable(r):
            ready[k] = ready.get(k, 0) + 1
    write('sources.csv', ['source', 'found', 'send_ready'],
          [[SOURCE_NAMES.get(k, k), n, ready.get(k, 0)]
           for k, n in sorted(found.items(), key=lambda x: -x[1])])

    us_found = sum(1 for r in master
                   if (r.get('country_flag') or '').split(' (')[0]
                   in ('', 'US', '?'))
    us_sent = sum(c['sent'] for c in camps
                  if country_of_campaign(c['name']) == 'US')
    uk_sent = sum(c['sent'] for c in camps
                  if country_of_campaign(c['name']) == 'UK')
    rows = [['US', us_found, m['list']['send_ready'], '', us_sent,
             'Live since September.']]
    for c, f, v, added, note in COUNTRY_EXTRA:
        rows.append([c, '' if f is None else f, '' if v is None else v,
                     added, uk_sent if c == 'UK' else '', note])
    write('countries.csv',
          ['country', 'leads_found', 'verified_or_ready', 'added_to_campaigns',
           'emails_sent', 'note'], rows)
    print('as of', as_of, '| written', datetime.datetime.now()
          .strftime('%H:%M'), '->', OUT)


if __name__ == '__main__':
    main()
