"""Copy v2 for E, G, D and H (Ahmed approved "sab mein", 2026-11-19).

Same learnings as SO v2 (so_copy_v2.py): cash and change, "No upfront cost"
instead of "we pay for the hardware", and the menu-mockup CTA. Differences:
- E: identical to SO (its {{POS}} is their POS), subject gets the name.
- G: {{POS}} is their online-ordering provider, D and H have no known POS,
  so they say "works with the POS you already have", not "on top of {{POS}}".
- H: only the hardware line and cash; CTA stays "Worth ten minutes?" (no new
  H leads are being added; this covers the ones already queued).
Touch 3 unchanged everywhere. Each replacement must match exactly once or
nothing is written. Backup first: build/sequences-backup-v1-rest-<date>.json.

  python pipeline/copy_v2_rest.py          # dry run
  python pipeline/copy_v2_rest.py --go     # PATCH + read back
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402

OLD_HW = ("Pye's kiosk takes walk-in orders at the counter, cash or card. "
          "You don't pay for the hardware. We do.")
NEW_HW_POS = ("Pye adds a self-order kiosk on top of {{POS}}. Guests order and pay at the "
              "counter, cash or card, and the kiosk gives change. Every order lands in "
              "{{POS}} like any other ticket. No upfront cost.")
NEW_HW_ANY = ("Pye's kiosk takes walk-in orders at the counter, cash or card, and gives "
              "change. It works with the POS you already have. No upfront cost.")
OLD_CTA = "We have a limited number of free kiosks left. Worth ten minutes?"
NEW_CTA = ("We have a limited number of free kiosks left. Want me to send a mockup of "
           "your menu on the kiosk?")

PLAN = {
    'E': {'names': ('Pye E-pos no-name', 'Pye E-pos named'),
          'subj': [('your {{POS}} setup', "{{Restaurant}}'s {{POS}} setup")],
          't1': [(OLD_HW, NEW_HW_POS), (OLD_CTA, NEW_CTA)],
          't2': [('We cover the hardware cost.', 'No upfront cost.'),
                 ('Want me to show how it sits alongside {{POS}}?', 'Worth ten minutes?')]},
    'G': {'names': ('Pye G-own-ordering no-name', 'Pye G-own-ordering named'),
          'subj': [],
          't1': [(OLD_HW, NEW_HW_ANY), (OLD_CTA, NEW_CTA)],
          't2': [('We cover the hardware cost.', 'No upfront cost.'),
                 ('Want me to show how it works alongside {{POS}}?', 'Worth ten minutes?')]},
    'D': {'names': ('Pye D-opening no-name', 'Pye D-opening named'),
          'subj': [],
          't1': [(OLD_HW, NEW_HW_ANY), (OLD_CTA, NEW_CTA)],
          't2': [('We cover the hardware cost.', 'No upfront cost.'),
                 ("Want me to show how it works with the POS you're using?", 'Worth ten minutes?')]},
    'H': {'names': ('Pye H-multi-location no-name', 'Pye H-multi-location named'),
          'subj': [],
          't1': [(OLD_HW, NEW_HW_ANY)],
          't2': [('We cover the hardware cost, and it runs',
                  "There's no upfront cost, and it runs")]},
}


def swap(text, pairs, where):
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            sys.exit('%s: expected 1 match for %r, found %d. Nothing written.' % (where, old[:50], n))
        text = text.replace(old, new)
    return text


def main():
    go = '--go' in sys.argv
    allc = {c['name']: c for c in paged('/api/v2/campaigns')}
    todo, backup = [], []
    for key, p in PLAN.items():
        for name in p['names']:
            c = allc.get(name)
            if not c:
                print('skip, not found:', name)
                continue
            if 'No upfront cost' in c['sequences'][0]['steps'][0]['variants'][0]['body']:
                print('%-32s already on v2, skipped' % name)
                continue
            backup.append({'id': c['id'], 'name': name, 'sequences': c['sequences']})
            seq = json.loads(json.dumps(c['sequences']))
            st = seq[0]['steps']
            for v in st[0]['variants']:
                v['subject'] = swap(v['subject'], p['subj'], name + ' subject')
                v['body'] = swap(v['body'], p['t1'], name + ' touch1')
            for v in st[1]['variants']:
                v['body'] = swap(v['body'], p['t2'], name + ' touch2')
            todo.append((key, c, seq))
            print('%-32s all replacements matched once' % name)
    path = os.path.join(HERE, '..', 'build', 'sequences-backup-v1-rest-%s.json' % dt.date.today())
    if os.path.exists(path):                      # keep earlier backups, add new ones
        old = json.load(open(path, encoding='utf-8'))
        have = {b['id'] for b in old}
        backup = old + [b for b in backup if b['id'] not in have]
    json.dump(backup, open(path, 'w', encoding='utf-8'), indent=1)
    print('backup ->', path)
    if not go:
        return
    for key, c, seq in todo:
        r = api('PATCH', '/api/v2/campaigns/%s' % c['id'], {'sequences': seq})
        if '_error' in r:
            sys.exit('PATCH failed for %s: %s' % (c['name'], r))
        back = api('GET', '/api/v2/campaigns/%s' % c['id'])['sequences'][0]['steps']
        b0, b1 = back[0]['variants'][0]['body'], back[1]['variants'][0]['body']
        ok = ('No upfront cost.' in b0 and 'We do.' not in b0
              and ('No upfront cost.' in b1 or "There's no upfront cost" in b1)
              and (key == 'H' or 'mockup of your menu' in b0))
        print('%-32s read back %s' % (c['name'], 'OK' if ok else 'MISMATCH'))


if __name__ == '__main__':
    main()
