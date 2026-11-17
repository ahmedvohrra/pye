"""Build one "your menu on a Pye kiosk" page per lead from a small JSON file.

Jegil (2026-11-12) asked for the Pye kiosk shown in the restaurant with its
own menu. Each lead gets data/kiosk_pages/<slug>.json (menu, prices, colours,
photos from the restaurant's own public site or ordering page) and this
renders docs/drafts/mockups/template.html into site/kiosk/<slug>/index.html.

The pages carry a real business's name and photos, so they are noindex, are
never linked from an index page, and each goes only to its own business.
Prices come from public menus and can be dated; the JSON's `note` says where.

  python pipeline/kiosk_pages.py            build every page
  python pipeline/kiosk_pages.py mr-gyros   build one
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
TEMPLATE = os.path.join(ROOT, 'docs', 'drafts', 'mockups', 'template.html')
DATA = os.path.join(ROOT, 'data', 'kiosk_pages')
OUT = os.path.join(ROOT, 'site', 'kiosk')
NEED = ['name', 'greet', 'colors', 'categories', 'locations', 'kicker', 'lede',
        'ticks', 'promo', 'math', 'for_line', 'sub_line', 'note']


def build(path, tpl):
    slug = os.path.splitext(os.path.basename(path))[0]
    d = json.load(open(path, encoding='utf-8'))
    miss = [k for k in NEED if k not in d]
    if miss:
        sys.exit('%s is missing %s' % (slug, ', '.join(miss)))
    for c in d['categories']:
        for it in c['items']:
            if not isinstance(it.get('price'), (int, float)):
                sys.exit('%s: %s has no price' % (slug, it.get('name')))
    blob = json.dumps(d, ensure_ascii=False).replace('</', '<\\/')
    html = tpl.replace('/*DATA*/{}', blob)
    os.makedirs(os.path.join(OUT, slug), exist_ok=True)
    open(os.path.join(OUT, slug, 'index.html'), 'w', encoding='utf-8').write(html)
    print('%-16s %d items -> site/kiosk/%s/' % (
        slug, sum(len(c['items']) for c in d['categories']), slug))


def main():
    tpl = open(TEMPLATE, encoding='utf-8').read()
    files = sorted(glob.glob(os.path.join(DATA, '*.json')))
    if len(sys.argv) > 1:
        files = [f for f in files if os.path.basename(f)[:-5] in sys.argv[1:]]
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, 'robots.txt'), 'w').write('User-agent: *\nDisallow: /\n')
    for f in files:
        build(f, tpl)


if __name__ == '__main__':
    main()
