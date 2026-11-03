"""Cross-brand email graph. Free, and it compounds.

Multi-unit operators frequently run more than one brand. If a person appears in
brand A's Item 20 WITH an email and in brand B's with only a name, brand A
answers brand B at no cost.

Every brand you harvest makes the next one cheaper, so run `add` on every lead
file you produce, then `fill` any name-only list before paying an enricher.

  python email_graph.py add ../data/dunkin_contactable_leads.csv
  python email_graph.py add ../data/other_brand_leads.csv
  python email_graph.py fill ../data/wingstop_names.csv -o wingstop_filled.csv
  python email_graph.py stats
"""
import argparse
import csv
import json
import os
import re
import sys

GRAPH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'email_graph.json')


def norm(first, last):
    f = re.sub(r'[^a-z]', '', (first or '').lower())
    l = re.sub(r'[^a-z]', '', (last or '').lower())
    return f + '|' + l if f and l else ''


def load():
    if os.path.exists(GRAPH):
        try:
            return json.load(open(GRAPH, encoding='utf-8'))
        except Exception:
            pass
    return {}


def save(g):
    json.dump(g, open(GRAPH, 'w', encoding='utf-8'), indent=0, sort_keys=True)


def cols(row):
    """Tolerate the different shapes the pipeline emits."""
    first = row.get('first_name') or ''
    last = row.get('last_name') or ''
    if not (first and last):
        full = row.get('contact_name') or row.get('full_name') or ''
        b = full.split()
        if len(b) >= 2:
            first, last = b[0], b[-1]
    return first, last, (row.get('email') or '').strip().lower()


def cmd_add(a):
    g = load()
    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    added = 0
    for r in rows:
        first, last, email = cols(r)
        k = norm(first, last)
        if not k or not email:
            continue
        rec = g.setdefault(k, {'emails': [], 'brands': [], 'names': [], 'states': []})
        st = (r.get('state') or '').strip().upper()
        if st and st not in rec['states']:
            rec['states'].append(st)
        if email not in rec['emails']:
            rec['emails'].append(email)
            added += 1
        b = (r.get('brand') or '').strip()
        if b and b not in rec['brands']:
            rec['brands'].append(b)
        nm = '{} {}'.format(first, last)
        if nm not in rec['names']:
            rec['names'].append(nm)
    save(g)
    print('{}: {} rows, {} new (name -> email) pairs. graph now {} people.'.format(
        os.path.basename(a.infile), len(rows), added, len(g)))


def cmd_fill(a):
    g = load()
    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    if not rows:
        sys.exit('empty input')
    filled = 0
    high = [0]
    for r in rows:
        first, last, email = cols(r)
        if email:
            continue
        rec = g.get(norm(first, last))
        if not rec or not rec['emails']:
            continue
        # Common names collide ("Jay Patel"). A shared state is weak corroboration,
        # so grade the match instead of pretending it is certain.
        st = (r.get('state') or '').strip().upper()
        same_state = bool(st and st in rec.get('states', []))
        r['email'] = rec['emails'][0]
        r['email_confidence'] = 'high' if same_state else 'low'
        r['email_source'] = 'graph:' + ','.join(rec['brands'][:3])
        filled += 1
        if same_state:
            high[0] += 1
    fields = list(rows[0].keys())
    for extra in ('email', 'email_source', 'email_confidence'):
        if extra not in fields:
            fields.append(extra)
    out = a.out or a.infile.replace('.csv', '_filled.csv')
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    print('filled {}/{} ({:.0%}) from the graph at zero cost -> {}'.format(
        filled, len(rows), filled / len(rows), out))
    if filled:
        print('  state-corroborated (high confidence): {}/{}'.format(high[0], filled))
        print('  verify the low-confidence ones before mailing; common names collide.')
    if not filled:
        print('nothing matched yet. The graph only pays off once several brands'
              '\nare in it, so keep running `add` on every lead file you build.')


def cmd_stats(a):
    g = load()
    multi = {k: v for k, v in g.items() if len(v['brands']) > 1}
    print('people in graph : {}'.format(len(g)))
    print('with an email   : {}'.format(sum(1 for v in g.values() if v['emails'])))
    print('seen in 2+ brands: {}'.format(len(multi)))
    for k, v in list(multi.items())[:10]:
        print('   {:24s} {:34s} {}'.format(v['names'][0], v['emails'][0], v['brands']))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('add'); p.add_argument('infile'); p.set_defaults(fn=cmd_add)
    p = sub.add_parser('fill'); p.add_argument('infile')
    p.add_argument('-o', '--out', default=None); p.set_defaults(fn=cmd_fill)
    p = sub.add_parser('stats'); p.set_defaults(fn=cmd_stats)
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
