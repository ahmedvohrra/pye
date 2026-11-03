"""Everything that would be embarrassing if it went out, checked in one pass.

Run this before any send, and after any change to the copy or the pipeline.
Each check exists because something like it actually happened:

  bad address      a malformed address is a hard bounce, and bounces cost more
                   than the row was ever worth
  merge fields     "Hi ," is the classic, and it ships at full volume
  wrong name       a filing listed Jennifer Deluca against chris@everydaycoffee.net
  raw names        "5411 EMPANADAS LLC runs its own online ordering" reads as a scrape
  unfilled proof   [TK] means Jegil has not given us the number yet
  foreign rows     a US kiosk pitch to a cafe in England is a spam complaint
  two per business two managers comparing an identical email is worse than one reading it
  literal None     a formatting slip that renders the word None into a sentence
  plural stores    "laid out for your stores?" sent to a one-location cafe
  plural stores    "laid out for your stores?" sent to a one-location cafe

It exits non-zero if anything fails, so it can gate a send rather than just
inform one.

  python preflight.py ../master_with_copy.csv
"""
import argparse
import collections
import csv
import re
import sys

BODY = ('touch1_body', 'touch2_body', 'touch3_body', 'touch4_body')
LEGAL = re.compile(r'\b(llc|inc|corp|ltd)\b\.?', re.I)

from sendable import sendable
from render_copy import FOOTER




def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(a.infile, encoding='utf-8-sig'))
            if sendable(r)]

    fails = []

    def check(label, bad, show=lambda r: r['email']):
        status = 'FAIL' if bad else 'ok  '
        print('{} {:<44} {}'.format(status, label, len(bad)))
        if bad:
            fails.append(label)
            for r in bad[:4]:
                print('       {}'.format(show(r)))

    print('{} rows would be sent. Checking each one.\n'.format(len(rows)))

    check('every row has a syntactically valid address',
          [r for r in rows
           if not re.fullmatch(r'[^@\s]+@[^@\s.]+(\.[^@\s.]+)+', r.get('email') or '')])

    check('no URL-encoded or mailto debris in an address',
          [r for r in rows
           if any(c in (r.get('email') or '') for c in '%:/' + chr(92))])

    check('no duplicate address',
          [r for i, r in enumerate(rows)
           if r['email'] in {x['email'] for x in rows[:i]}])

    check('no unresolved merge field',
          # Single braces only. Instantly's own variables are written
          # {{likeThis}} and are MEANT to survive into the sent mail:
          # {{sendingAccountFirstName}} resolves per sending mailbox at
          # send time. The old pattern matched the inner {sendingAcc...}
          # and failed all 1,300 rows on 2026-10-10.
          [r for r in rows
           if re.search(r'(?<!\{)\{\w+\}(?!\})',
                        ' '.join(r.get(k, '') for k in BODY))
           or (r.get('merge_field_problem') or '').strip()])

    check('no empty greeting',
          [r for r in rows if re.search(r'\bHi\s*,', r.get('touch1_body', ''))])

    # CAN-SPAM: a postal address and an opt-out in every commercial email, not
    # just the first of a thread. Sending without one is the kind of mistake
    # that is only found after the fact.
    # Compared against render_copy's own FOOTER, not against a copy of its
    # words. The old version looked for the literal string "no thanks", and
    # when the opt-out was reworded on 2026-10-14 to "Not for you? Reply and
    # I'll stop." this check failed all 1,194 rows while the copy was
    # perfectly correct. A check that holds its own copy of the text it is
    # checking will drift away from it sooner or later.
    check('postal address and opt-out in every touch',
          [r for r in rows
           if not all(FOOTER.strip() in (r.get(k) or '') for k in BODY)])

    check('named copy only where a name exists',
          [r for r in rows if r.get('copy_variant') == 'named'
           and not (r.get('first_name') or '').strip()])

    check('no role inbox greeted by a person name',
          [r for r in rows if r.get('copy_variant') == 'named'
           and r.get('email_type') == 'role'])

    # One capitalised word is styling: SOMA Restaurant, SAJJ Mediterranean and
    # LOVE Korean BBQ are all written that way on purpose. Two in a row is a
    # scrape: "BANGKOK STREET Thai Street Food" is a name with its tagline stuck
    # on. So only the second shape fails, and the first is listed to look at.
    def caps_run(r):
        line = r.get('touch1_body', '').split('\n')[0]
        words = re.findall(r"[A-Za-z][A-Za-z'&]*", line)
        run = best = 0
        for w in words:
            run = run + 1 if (w.isupper() and len(w) > 2) else 0
            best = max(best, run)
        return best

    check('no scraped name or legal suffix in the copy',
          [r for r in rows
           if caps_run(r) >= 2 or LEGAL.search(r.get('touch1_body', '').split('\n')[0])],
          show=lambda r: r.get('touch1_body', '').split('\n')[0][:70])

    styled = [r for r in rows if caps_run(r) == 1]
    print('     {:<44} {}'.format('(styled names, look but do not fix blindly)',
                                  len(styled)))
    for r in styled[:5]:
        print('       {}'.format(r.get('restaurant', '')[:60]))

    # The restaurant name on a row can belong to a different business than the
    # inbox: "Iggy's Place" with hello@cassavasf.com (2026-09-15). The copy then
    # greets the reader with someone else's name. Sister brands legitimately
    # look the same (IKI Nori on ikiramen.com), so this is a list to read, not
    # a failure. Franchise rows are skipped: their domain is the owner's
    # company, not the brand. Rows fixed in name_overrides.csv are skipped.
    import csv as _csv, os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from location_rules import _fuzzy, _label, FREEMAIL
    _ov = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'name_overrides.csv')
    overridden = ({(x.get('domain') or '').strip().lower()
                   for x in _csv.DictReader(open(_ov, encoding='utf-8-sig'))}
                  if _os.path.exists(_ov) else set())

    def name_mismatch(r):
        if (r.get('sequence') or '').startswith('D'):
            return False
        dom = (r.get('domain') or '').lower()
        site = _label(r.get('website') or '')
        if dom in overridden or (site and any(site == _label('https://' + o) for o in overridden)):
            return False
        web_ok = _fuzzy(r.get('restaurant'), site) if site else None
        dom_ok = _fuzzy(r.get('restaurant'), _label('https://' + dom)) if dom and dom not in FREEMAIL else None
        return not web_ok and not dom_ok and (web_ok is not None or dom_ok is not None)

    mism = [r for r in rows if name_mismatch(r)]
    print('     {:<44} {}'.format('(name matches neither site nor inbox, read)', len(mism)))
    for r in mism[:8]:
        print('       {:<30} {:<34} {}'.format(r.get('restaurant', '')[:30],
                                               r.get('email', '')[:34], r.get('website', '')[:40]))

    check('no unfilled proof point',
          [r for r in rows if '[TK]' in ' '.join(r.get(k, '') for k in BODY)])

    check('no literal None rendered into a sentence',
          [r for r in rows if re.search(r'\bNone\b',
                                        ' '.join(r.get(k, '') for k in BODY))],
          show=lambda r: r['email'] + ' | ' + r.get('restaurant', ''))

    # "your store" is real copy, so the thing worth catching is the fallback
    # firing: a row with a sequence and no trading name to put in the sentence
    check('every row has a name to put in the copy',
          [r for r in rows if not (r.get('restaurant') or '').strip()],
          show=lambda r: r['email'] + ' | ' + (r.get('sequence') or ''))

    # a line that says "your stores" assumes there is more than one
    check('no plural-store line sent to a single site',
          [r for r in rows
           if 'your stores' in ' '.join(r.get(k, '') for k in BODY)
           and (r.get('units_seen') or '1') in ('', '1', '2')],
          show=lambda r: r['email'] + ' | units_seen=' + (r.get('units_seen') or '?'))

    check('no row flagged as not a US restaurant',
          [r for r in rows if (r.get('country_flag') or '')[:1] not in ('', '?', 'U')])

    dom = collections.Counter(r.get('domain') for r in rows if r.get('domain'))
    from mail_domains import is_consumer
    check('one contact per business domain',
          [r for r in rows if dom[r.get('domain')] > 1
           and not is_consumer(r.get('domain'))],
          show=lambda r: r['email'] + ' | ' + r.get('domain', ''))

    check('every row states a signal',
          [r for r in rows if not (r.get('signal') or '').strip()])

    print()
    if fails:
        print('{} checks failed: {}'.format(len(fails), '; '.join(fails)))
        sys.exit(1)
    print('all checks passed. {} rows are safe to send once verified.'.format(len(rows)))


if __name__ == '__main__':
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
