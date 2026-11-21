"""Build the stand-alone scoreboard page for Vercel from build/scoreboard/*.csv.

Embeds totals, segments and breakdown in site/public/index.html. The
interested-leads list (names and phones) is left out on purpose: the page goes
on the open web behind a password, and Ahmed took that table off the
scoreboard on 2026-11-12.

  python pipeline/scoreboard_data.py     # refresh the CSVs first
  python pipeline/scoreboard_site.py     # writes site/public/index.html
  cd site && vercel deploy --prod        # publish
"""
import csv
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'build', 'scoreboard')
SITE = os.path.join(ROOT, 'site')


def rows(name):
    with io.open(os.path.join(SRC, name), encoding='utf-8') as f:
        return list(csv.DictReader(f))


def main():
    data = {k: rows(k + '.csv') for k in ('totals', 'segments', 'breakdown')}
    blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    tpl = io.open(os.path.join(SITE, 'template.html'), encoding='utf-8').read()
    out = os.path.join(SITE, 'public', 'index.html')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    io.open(out, 'w', encoding='utf-8').write(tpl.replace('__DATA__', blob))
    print('wrote', out, '| as of', data['totals'][0]['as_of'])


if __name__ == '__main__':
    main()
