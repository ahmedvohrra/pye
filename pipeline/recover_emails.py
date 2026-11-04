"""Second pass at the rows that have a POS but no stored email.

Roughly 1,400 harvested venues carry a detected ordering vendor and no address.
That is the most valuable gap in the list: the trigger is already proven, so
every address recovered here is a send-ready row, not just a contact.

A sample of 80 recovered 14%. The misses are real -- most restaurant sites
publish a contact form and nothing else -- so this is a second pass, not a fix
for a broken first one. Two things did change since that first pass ran:

  * consumer mailboxes on old ISP domains (bellsouth, sbcglobal, rr.com) used to
    be discarded, and that is where owner-operated independents live
  * stylesheets are no longer read, so a webfont's copyright header can no
    longer be adopted as the restaurant's address

It writes back into the same *_pos.csv files, filling `rest_email` only where it
is empty. It never overwrites an address we already had.

  python recover_emails.py                 every city
  python recover_emails.py --city chicago  one of them
"""
import argparse
import collections
import csv
import os
import sys
import concurrent.futures as cf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restaurant_email as RE

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'data', 'raw')


def needs_email(r):
    return (r.get('pos_vendor') and r.get('website')
            and not (r.get('rest_email') or '').strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--city', default='')
    ap.add_argument('--workers', type=int, default=16)
    a = ap.parse_args()

    files = sorted(f for f in os.listdir(RAW) if f.endswith('_pos.csv')
                   and (not a.city or f.startswith(a.city)))
    grand = collections.Counter()
    for f in files:
        path = os.path.join(RAW, f)
        rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
        todo = [r for r in rows if needs_email(r)]
        if not todo:
            continue

        def work(r):
            try:
                found = RE.emails_on_site(r['website'])
            except Exception:
                return r, '', 'none', {}
            e, g = RE.pick_best(found)
            return r, e, g, RE.provenance_of(found, e, prefix='rest_')

        found_n = 0
        with cf.ThreadPoolExecutor(a.workers) as ex:
            for r, e, g, prov in ex.map(work, todo):
                if e:
                    r['rest_email'] = e
                    r['rest_email_grade'] = g
                    r.update(prov)
                    found_n += 1
                    grand[g] += 1

        # rows[0] may predate provenance, so add the columns or they are dropped
        fields = list(rows[0].keys())
        fields += [k for k in ('rest_' + c for c in RE.provenance.COLUMNS)
                   if k not in fields]
        with open(path, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
        print('{:<22} {:4d} retried, {:3d} recovered ({:.0f}%)'.format(
            f, len(todo), found_n, 100 * found_n / len(todo)), flush=True)

    print('\nrecovered {} addresses'.format(sum(grand.values())))
    for g, n in grand.most_common():
        print('  {:14s} {}'.format(g, n))
    print('\nnow rebuild:  python rebuild.py')


if __name__ == '__main__':
    main()
