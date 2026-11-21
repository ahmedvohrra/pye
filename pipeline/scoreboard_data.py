"""The numbers behind Jegil's campaign scoreboard (a claude.ai Artifact).

Reads only: build/metrics.json and one read-only Instantly analytics call (for
leads loaded per campaign), master_with_copy.csv through sendable() and the ICP
rule, data/replies.csv, and docs/drafts/interested-leads.csv, which is the
hand-kept list of everyone who replied with interest. Nothing is sent.

Writes four small CSVs to build/scoreboard/. Upload them to the Artifact to
refresh the page (see docs/SCOREBOARD.md).

  python pipeline/dashboard_data.py -o build/metrics.json
  python pipeline/scoreboard_data.py
"""
import collections
import csv
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                  # noqa: E402
from icp_rule import units                                     # noqa: E402
from instantly_api import api                                  # noqa: E402

OUT = os.path.join(ROOT, 'build', 'scoreboard')

# Campaign prefix -> segment, in the order the page shows them.
SEGMENTS = [
    ('H', 'Multi-location, 3 or more units'),
    ('SO', 'Single site on Shift4 (SkyTab) or SpotOn'),
    ('D', 'Opening a new franchise store'),
    ('G', 'Uses its own online ordering'),
    ('E', 'We can see their POS'),
    ('UK', 'UK multi-site groups'),
]
SEG_OF = {'CS': 'D'}            # Cold Stone franchisees are openings too
# Canada campaigns are named CA-A-..., CA-B-..., CA-C-...
CANADA_LOADED = 279             # from the Canada session until analytics lists them

# Typed by hand until these leads live in the master or a campaign.
CANADA = {'found': 267, 'verified': 156}
NEW_THIS_WEEK = [('SkyTab and SpotOn directory finds', 329),
                 ('San Diego restaurants', 134)]


def seg_code(campaign):
    code = campaign.replace('Pye ', '').split('-')[0].strip()
    if code == 'CA':
        return 'CA'
    return SEG_OF.get(code, code)


def write(name, cols, rows):
    os.makedirs(OUT, exist_ok=True)
    with io.open(os.path.join(OUT, name), 'w', encoding='utf-8',
                 newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    print('   %-14s %d rows' % (name, len(rows)))


def pct(a, b):
    return round(100.0 * a / b, 2) if b else ''


def main():
    m = json.load(io.open(os.path.join(ROOT, 'build', 'metrics.json'),
                          encoding='utf-8'))
    master = list(csv.DictReader(io.open(
        os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8')))
    interested = list(csv.DictReader(io.open(
        os.path.join(ROOT, 'docs', 'drafts', 'interested-leads.csv'),
        encoding='utf-8-sig')))

    an = api('GET', '/api/v2/campaigns/analytics') or []
    if isinstance(an, dict):
        an = an.get('items') or []
    loaded = collections.Counter()
    for c in an:
        loaded[seg_code(c.get('campaign_name') or '')] += int(
            c.get('leads_count') or 0)

    seg = collections.defaultdict(collections.Counter)
    for c in m['campaigns']:
        s = seg[seg_code(c['name'])]
        for k in ('sent', 'reached', 'human', 'bounced'):
            s[k] += c[k]
    for r in interested:
        code = SEG_OF.get(r['Sequence'].strip(), r['Sequence'].strip())
        seg[code]['interested'] += 1
        if 'meeting' in r['Priority'].lower():
            seg[code]['meetings'] += 1

    rows = []
    for code, label in SEGMENTS:
        s = seg[code]
        # Instantly misses some human replies that we read by hand, so a
        # segment never shows fewer replies than interested people.
        replied = max(s['human'], s['interested'])
        rows.append([label, loaded[code], s['reached'], replied,
                     s['interested'], s['meetings'], pct(replied,
                     s['reached']), pct(s['bounced'], s['sent'])])
    s = seg['CA']
    rows.append(['Canada (just started)', loaded['CA'] or CANADA_LOADED,
                 s['reached'], max(s['human'], s['interested']),
                 s['interested'], s['meetings'],
                 pct(s['human'], s['reached']), pct(s['bounced'], s['sent'])])
    write('segments.csv',
          ['segment', 'contacts_loaded', 'reached', 'replied', 'interested',
           'meetings', 'reply_rate', 'bounce_rate'], rows)

    t, rp = m['totals'], m['replies']
    meetings = sum(1 for r in interested if 'meeting' in r['Priority'].lower())
    write('totals.csv',
          ['as_of', 'people_reached', 'emails_sent', 'people_replied',
           'interested', 'meetings', 'reply_rate', 'bounce_rate',
           'send_ready', 'new_this_week', 'canada_verified'],
          [[m.get('generated_at', '')[:10], t['reached'], t['sent'],
            rp['a_person'], len(interested), meetings,
            pct(rp['a_person'], t['reached']), pct(t['bounced'], t['sent']),
            m['list']['send_ready'], sum(n for _, n in NEW_THIS_WEEK),
            CANADA['verified']]])

    # Size and POS of every lead that fits Jegil's rule, mailed or not yet.
    fit = [r for r in master
           if (r.get('icp_verdict') or '').startswith('pass')]
    size = collections.Counter()
    for r in fit:
        n = units(r)
        if 'opening' in (r.get('icp_verdict') or ''):
            size['Opening a new store'] += 1
        elif n >= 10:
            size['10 or more sites'] += 1
        elif n >= 3:
            size['3 to 9 sites'] += 1
        elif n == 2:
            size['2 sites'] += 1
        elif n == 1:
            size['1 site'] += 1
        else:
            size['Not counted yet'] += 1
    order = ['10 or more sites', '3 to 9 sites', '2 sites', '1 site',
             'Opening a new store', 'Not counted yet']
    ready = collections.Counter()
    pos = collections.Counter()
    names = {'SkyTab': 'Shift4 (SkyTab)', 'SpotOn': 'SpotOn', 'Toast': 'Toast',
             'Square': 'Square', 'Clover': 'Clover'}
    for r in fit:
        v = r.get('pos_vendor') or ''
        pos[names.get(v, 'Other system' if v else 'Not detected')] += 1
    write('breakdown.csv', ['group', 'label', 'leads'],
          [['Sites', k, size[k]] for k in order if size[k]] +
          [['POS', k, n] for k, n in pos.most_common()] +
          [['New this week', k, n] for k, n in NEW_THIS_WEEK])
    # The call list for Jegil: business phones are published lines taken by
    # hand from each restaurant's own site (CLAUDE.md, 2026-11-12 exception).
    write('leads.csv',
          ['business', 'lead', 'city', 'locations', 'pos', 'phone', 'asked',
           'next_step', 'status'],
          [[r['Business'], r['Lead'], r['City'], r['Locations'], r['POS'],
            r['Phone'], r['What they asked'], r['Next step'], r['Priority']]
           for r in interested])
    print('fits the rule:', len(fit), '| send-ready:',
          sum(1 for r in master if sendable(r)))


if __name__ == '__main__':
    main()
