"""SO copy v2 (Ahmed approved 2026-11-19): applied to both SO campaigns.

Touch 1: subject with the restaurant's name; kiosk sits on top of their POS;
cash and change; "No upfront cost" instead of "we pay for the hardware";
CTA offers a menu mockup. Touch 2: "No upfront cost", CTA "Worth ten
minutes?". Touch 3 unchanged. Every other word stays as it is live.

Each replacement must match exactly once or nothing is written. The live
sequences are backed up first to build/sequences-backup-so-v1-<date>.json.

  python pipeline/so_copy_v2.py          # dry run, shows the diff
  python pipeline/so_copy_v2.py --go     # PATCH, then read back and check
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402

NAMES = ('Pye SO-spoton-skytab no-name', 'Pye SO-spoton-skytab named')
SUBJ = [('your {{POS}} setup', "{{Restaurant}}'s {{POS}} setup")]
T1 = [("Pye's kiosk takes walk-in orders at the counter, cash or card. "
       "You don't pay for the hardware. We do.",
       "Pye adds a self-order kiosk on top of {{POS}}. Guests order and pay at the "
       "counter, cash or card, and the kiosk gives change. Every order lands in "
       "{{POS}} like any other ticket. No upfront cost."),
      ("We have a limited number of free kiosks left. Worth ten minutes?",
       "We have a limited number of free kiosks left. Want me to send a mockup of "
       "your menu on the kiosk?")]
T2 = [("We cover the hardware cost.", "No upfront cost."),
      ("Want me to show how it sits alongside {{POS}}?", "Worth ten minutes?")]


def swap(text, pairs, where):
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            sys.exit('%s: expected 1 match for %r, found %d. Nothing written.' % (where, old[:50], n))
        text = text.replace(old, new)
    return text


def main():
    go = '--go' in sys.argv
    camps = [c for c in paged('/api/v2/campaigns') if c['name'] in NAMES]
    if len(camps) != len(NAMES):
        sys.exit('found %d of %d SO campaigns' % (len(camps), len(NAMES)))
    backup = os.path.join(HERE, '..', 'build', 'sequences-backup-so-v1-%s.json' % dt.date.today())
    json.dump([{'id': c['id'], 'name': c['name'], 'sequences': c['sequences']} for c in camps],
              open(backup, 'w', encoding='utf-8'), indent=1)
    print('backup ->', backup)
    for c in camps:
        seq = json.loads(json.dumps(c['sequences']))
        steps = seq[0]['steps']
        for v in steps[0]['variants']:
            v['subject'] = swap(v['subject'], SUBJ, c['name'] + ' touch1 subject')
            v['body'] = swap(v['body'], T1, c['name'] + ' touch1 body')
        for v in steps[1]['variants']:
            v['body'] = swap(v['body'], T2, c['name'] + ' touch2 body')
        print('%s: all 5 replacements matched once' % c['name'])
        if not go:
            continue
        r = api('PATCH', '/api/v2/campaigns/%s' % c['id'], {'sequences': seq})
        if '_error' in r:
            sys.exit('PATCH failed for %s: %s' % (c['name'], r))
        back = api('GET', '/api/v2/campaigns/%s' % c['id'])
        b0 = back['sequences'][0]['steps'][0]['variants'][0]
        b1 = back['sequences'][0]['steps'][1]['variants'][0]
        ok = ("{{Restaurant}}'s {{POS}} setup" == b0['subject'] and 'No upfront cost.' in b0['body']
              and 'mockup of your menu' in b0['body'] and 'No upfront cost.' in b1['body']
              and 'Worth ten minutes?' in b1['body'] and "We do." not in b0['body'])
        print('%s: read back %s' % (c['name'], 'OK' if ok else 'MISMATCH'))


if __name__ == '__main__':
    main()
