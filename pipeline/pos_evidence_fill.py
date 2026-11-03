"""Re-read the sites whose POS we name in the copy but cannot show evidence for.

Sequences E, E2, F and G put the vendor in the subject line: "your SkyTab
setup". The row is supposed to carry pos_evidence, the exact string matched on
their page, because that is what the spot check hands Jegil and what the
COLUMN GUIDE tells a reader to check.

51 send-ready rows name a vendor with that column empty. They come from scrape
passes that ran before detect() started returning its evidence, so the vendor
is probably right and simply undocumented. "Probably right" is not something to
put in a subject line, so the sites are read again.

Three outcomes, and each is written down rather than resolved silently:

  confirmed   the same vendor, now with the string that proves it
  changed     a different vendor: the old label was wrong
  gone        nothing found now, so the claim has no support today

Only `confirmed` should keep its sequence. The other two are for a human.

  python pos_evidence_fill.py
"""
import collections
import csv
import os
import sys
import concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import pos_detect as P                                       # noqa: E402
from sendable import sendable                                # noqa: E402

OUT = os.path.join(ROOT, 'data', 'locations', 'pos_evidence_fill.csv')
COLS = ['website', 'claimed_vendor', 'found_vendor', 'confidence',
        'evidence', 'outcome']
NAMED_IN_COPY = ('E', 'E2', 'F', 'G')


def read(job):
    site, claimed = job
    html = P.fetch(site, timeout=12, deadline=28)
    if not html:
        return {'website': site, 'claimed_vendor': claimed,
                'outcome': 'unreachable'}
    vendor, conf, ev, _all = P.detect(html)
    if not vendor:
        return {'website': site, 'claimed_vendor': claimed,
                'outcome': 'gone'}
    return {'website': site, 'claimed_vendor': claimed, 'found_vendor': vendor,
            'confidence': conf, 'evidence': (ev or '')[:200],
            'outcome': 'confirmed' if vendor == claimed else 'changed'}


def main():
    rows = [r for r in csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r)]
    todo, seen = [], set()
    for r in rows:
        if (r['sequence'][:2].strip() in NAMED_IN_COPY and r.get('pos_vendor')
                and not (r.get('pos_evidence') or '').strip() and r.get('website')):
            if r['website'] not in seen:
                seen.add(r['website'])
                todo.append((r['website'], r['pos_vendor']))

    print('%d send-ready, %d name a POS with no evidence' % (len(rows), len(todo)),
          flush=True)
    if not todo:
        return

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fh = open(OUT, 'w', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
    w.writeheader()

    tally = collections.Counter()
    with cf.ThreadPoolExecutor(12) as ex:
        for out in ex.map(read, todo):
            w.writerow(out)
            fh.flush()
            tally[out['outcome']] += 1
    fh.close()

    print('\n%d sites read -> %s' % (sum(tally.values()), OUT))
    for k, c in tally.most_common():
        print('  %-14s %4d' % (k, c))

    for label in ('changed', 'gone'):
        bad = [r for r in csv.DictReader(open(OUT, encoding='utf-8-sig'))
               if r['outcome'] == label]
        if bad:
            print('\n%s:' % label)
            for r in bad[:20]:
                print('  %-40s claimed %-12s found %s'
                      % (r['website'][:40], r['claimed_vendor'],
                         r['found_vendor'] or '-'))


if __name__ == '__main__':
    main()
