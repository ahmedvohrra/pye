"""Draw the send-ready list's geography as one PNG, sized for a phone.

Jegil asked for a state and city breakdown he could open on WhatsApp, so this
is portrait, large type, and readable without zooming. Everything on it is
counted from master_with_copy.csv at run time; nothing is typed in.

  python breakdown_png.py -o ../build/pye-geography.png
"""
import argparse
import collections
import csv
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

W = 1200
N_STATES, N_CITIES = 20, 16
# Height is computed from the rows actually drawn. Fixing it meant the city
# list ran off the bottom and the footer printed on top of it.
H = 470 + N_STATES * 54 + 126 + 136 + N_CITIES * 50 + 150
BG = (251, 251, 248)
INK = (23, 34, 59)
MUTED = (90, 100, 114)
ACCENT = (224, 102, 43)
BAR = (215, 221, 228)
LINE = (227, 230, 228)

# Windows ships these; fall back to the bundled default rather than crashing
# on a machine that does not.
def font(size, bold=False):
    for name in (('arialbd.ttf', 'seguisb.ttf') if bold else ('arial.ttf', 'segoeui.ttf')):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--out',
                    default=os.path.join(ROOT, 'build', 'pye-geography.png'))
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r)]
    states = collections.Counter(r['state'] for r in rows if r['state'])
    cities = collections.Counter((r['city'], r['state'])
                                 for r in rows if r['city'] and r['state'])
    no_state = sum(1 for r in rows if not r['state'])

    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    y = 70

    d.text((70, y), 'PYE OUTBOUND', font=font(30, True), fill=ACCENT)
    y += 52
    d.text((70, y), 'Where the list is', font=font(72, True), fill=INK)
    y += 100
    d.text((70, y), '%d contacts ready to mail, across %d states and %d cities'
           % (len(rows), len(states), len(cities)), font=font(32), fill=MUTED)
    y += 76
    d.line([(70, y), (W - 70, y)], fill=LINE, width=2)
    y += 60

    # ---- states -------------------------------------------------------
    d.text((70, y), 'By state', font=font(44, True), fill=INK)
    y += 76
    top = states.most_common(N_STATES)
    widest = top[0][1]
    for code, n in top:
        # stop the bar short of the number column, or the longest bar prints
        # underneath its own figure
        bar_w = int((W - 430) * n / widest)
        d.rounded_rectangle([250, y - 4, 250 + bar_w, y + 34], 6,
                            fill=ACCENT if code in ('CA', 'NY', 'IL', 'TX') else BAR)
        d.text((70, y), code, font=font(34, True), fill=INK)
        d.text((W - 70, y), str(n), font=font(34, True), fill=INK, anchor='ra')
        y += 54

    y += 10
    rest = sum(n for c, n in states.most_common()[N_STATES:])
    d.text((70, y), '%d more states' % (len(states) - N_STATES), font=font(30), fill=MUTED)
    d.text((W - 70, y), str(rest), font=font(30), fill=MUTED, anchor='ra')
    y += 48
    if no_state:
        d.text((70, y), 'State not recorded', font=font(30), fill=MUTED)
        d.text((W - 70, y), str(no_state), font=font(30), fill=MUTED, anchor='ra')
        y += 48

    y += 30
    d.line([(70, y), (W - 70, y)], fill=LINE, width=2)
    y += 60

    # ---- cities -------------------------------------------------------
    d.text((70, y), 'Top cities', font=font(44, True), fill=INK)
    y += 76
    for (city, st), n in cities.most_common(N_CITIES):
        d.text((70, y), '%s, %s' % (city[:26], st), font=font(32), fill=INK)
        d.text((W - 70, y), str(n), font=font(32, True), fill=INK, anchor='ra')
        y += 50

    y += 20
    d.text((70, y), '%d cities in total' % len(cities), font=font(30), fill=MUTED)

    y += 60
    import datetime
    d.text((70, y), 'Counted from the live list, %s'
           % datetime.date.today().strftime('%d %B %Y'), font=font(26), fill=MUTED)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    img.save(a.out, 'PNG')
    print('%d contacts, %d states, %d cities -> %s'
          % (len(rows), len(states), len(cities), a.out))


if __name__ == '__main__':
    main()
