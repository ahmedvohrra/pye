"""Fix what the 2026-11-01 audit found, without a rebuild.

Two findings, and neither turned out to be what it looked like.

Nine rows asserted "You take online orders through ChowNow at X" while
carrying no evidence string and pos_confidence 'low'. The obvious move was
to block all nine. Refetching the nine sites found a real ordering link on
eight of them, so blocking would have thrown away eight good leads over a
claim nobody had checked. The evidence is written onto the row here, which
is the point of the rule: a vendor we name is a vendor we can show. Only
poquitomas.com stays blocked, and only because the site refuses the
connection outright, so the claim cannot be proven either way.

The Star Hotel row rendered as "You're running SkyTab at The Star Hotel 246
SILVER ST, ELKO, NV 89801" because the scrape appended the street address
to the business name. The row itself is fine: elkostarhotel.com is a
restaurant and the SkyTab evidence is a real online.skytab.com link. So the
name is cleaned rather than the row dropped, in the master and in the four
rendered bodies, and in name_overrides.csv so a future rebuild gets it
right too.

  python fix_audit_2026_11_01.py          # report
  python fix_audit_2026_11_01.py --go     # write it
"""
import argparse
import csv
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

MASTER = os.path.join(ROOT, 'master_with_copy.csv')
OVERRIDES = os.path.join(HERE, 'name_overrides.csv')
TOUCHES = ('touch1_subject', 'touch1_body', 'touch2_body', 'touch3_body',
           'touch4_body')

# refetched 2026-11-01, the matched anchor kept verbatim
CONFIRMED = {
    'info@sfbarbara.com':
        'href="https://ordering.chownow.com/order/21644/locations"',
    'info@caffecentral.com':
        'href="https://eat.chownow.com/discover/restaurant/3160"',
    'crepesoncole@gmail.com':
        '"urlTemplate":"https://ordering.chownow.com/order/18955/locations"',
    'gakusanjose@gmail.com':
        '"Order Online","url":"https://direct.chownow.com/order/22647/locations"',
    'hamitbachsd@gmail.com':
        'href="https://order.chownow.com/order/38801/locations"',
    'eatindya@gmail.com':
        'href="https://order.chownow.com/order/27198/locations"',
    'primopizzasf@aol.com':
        'href="https://direct.chownow.com/order/29410/locations/43"',
    'yoga@trilogysanctuary.com':
        'href="https://ordering.chownow.com/order/2480/locations"',
}
UNPROVABLE = {
    # the prefix has to be one of sendable.BLOCKED or the row stays
    # mailable while reading as though it were stopped, which is the exact
    # direction sendable.py exists to stop failing in
    'mr.mas@poquitomas.com':
        'suppressed: vendor claim unprovable, poquitomas.com refuses the '
        'connection so the ChowNow line cannot be evidenced (2026-11-01)',
}
STAR = ('elkostarcatering@yahoo.com',
        'The Star Hotel 246 SILVER ST, ELKO, NV 89801', 'The Star Hotel')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--go', action='store_true')
    args = ap.parse_args()

    rows = list(csv.DictReader(io.open(MASTER, encoding='utf-8-sig')))
    before = sum(1 for r in rows if sendable(r))
    ev, blocked, renamed = 0, [], 0

    for r in rows:
        e = (r.get('email') or '').strip().lower()

        if e in CONFIRMED:
            r['pos_evidence'] = CONFIRMED[e]
            r['pos_confidence'] = 'high'
            ev += 1

        elif e in UNPROVABLE:
            parts = [x.strip() for x in (r.get('blocked_reason') or '').split(';')
                     if x.strip()]
            if UNPROVABLE[e] not in parts:
                parts.append(UNPROVABLE[e])
                r['blocked_reason'] = '; '.join(parts)
                if 'mailable' in r:
                    r['mailable'] = 'no'
                blocked.append(r)

        elif e == STAR[0]:
            old, new = STAR[1], STAR[2]
            if r.get('restaurant') == old:
                r['restaurant'] = new
                renamed += 1
            for c in TOUCHES:
                if c in r and old in (r[c] or ''):
                    r[c] = r[c].replace(old, new)

    print('%d rows given a real ChowNow evidence string' % ev)
    print('%d row blocked as unprovable' % len(blocked))
    print('%d row renamed' % renamed)
    star = [r for r in rows if (r.get('email') or '').lower() == STAR[0]][0]
    print()
    print('Star Hotel now reads:')
    print('   %s' % (star.get('touch1_body') or '').replace('<br />', ' ')[:120])

    if not args.go:
        print()
        print('report only. Re-run with --go to write it.')
        return

    with io.open(MASTER, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # so a rebuild does not undo the rename
    have = {r['domain'] for r in csv.DictReader(io.open(OVERRIDES,
                                                        encoding='utf-8-sig'))}
    if 'elkostarhotel.com' not in have:
        with io.open(OVERRIDES, 'a', encoding='utf-8', newline='') as f:
            csv.writer(f).writerow([
                'elkostarhotel.com', STAR[2],
                'harvested with the street address appended: "%s". The row is '
                'a real restaurant with a real SkyTab link, only the name was '
                'dirty (checked 2026-11-01)' % STAR[1]])
        print('name_overrides.csv: elkostarhotel.com added')

    after = sum(1 for r in rows if sendable(r))
    print('send-ready %d -> %d' % (before, after))


if __name__ == '__main__':
    main()
