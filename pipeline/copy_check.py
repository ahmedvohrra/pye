"""Read back every campaign and prove the copy is what we think it is.

Three separate questions, because each has bitten us already:

  1  Does Instantly hold what we built?
     On 2026-10-09 all twelve campaigns existed with the right subjects, the
     right number of steps and the right delays, and every body was nothing
     but <br /> tags. The API accepted them and reported success. The only
     reason we found out was Ahmed asking to see them in the browser. A
     campaign that exists is not a campaign that is correct.

  2  Who are we greeting by name, and on what kind of address?
     "Hi Lauren," went to 1bb-guestexperience@1hotels.com. "Hi Akshat," went
     to catering@tc2go.com. Both passed every rule we had at the time. This
     lists every inbox shape in the send list and says which copy it gets,
     so the question is answered by reading rather than by trusting.

  3  What does each variant actually look like, filled in?
     Not the template with {{POS}} in it. A real row, rendered, the way it
     lands.

Nothing here changes anything. It reads and it reports.

  python copy_check.py                 all three sections
  python copy_check.py --greetings     just the inbox report
  python copy_check.py --no-remote     skip Instantly, local checks only
"""
import argparse
import collections
import csv
import html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402

TEMPLATES = os.path.join(ROOT, 'build', 'instantly')
MASTER = os.path.join(ROOT, 'master_with_copy.csv')


def rows():
    return [r for r in csv.DictReader(open(MASTER, encoding='utf-8-sig'))
            if sendable(r)]


def words(s):
    """Plain words of a body, so HTML and whitespace cannot hide a difference."""
    s = re.sub(r'<br\s*/?>', '\n', s or '', flags=re.I)
    s = re.sub(r'</div>', '\n', s, flags=re.I)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def read_template(path):
    """-> (subject, [step bodies]) from one exported *_template.txt."""
    subject, steps, cur = '', [], None
    for line in open(path, encoding='utf-8'):
        if line.startswith('SUBJECT:'):
            subject = line.split(':', 1)[1].strip()
        elif line.startswith('----- STEP'):
            cur = []
            steps.append(cur)
        elif cur is not None:
            cur.append(line.rstrip('\n'))
    return subject, ['\n'.join(s).strip() for s in steps]


# --------------------------------------------------------------- 1. remote
def check_remote():
    import instantly_api as A
    print('=' * 72)
    print('1. WHAT INSTANTLY ACTUALLY HOLDS')
    print('=' * 72)
    r = A.api('GET', '/api/v2/campaigns', None, {'limit': 100}) or {}
    live = {str(c.get('name')): c for c in (r.get('items') or [])}

    local = {}
    for p in sorted(os.listdir(TEMPLATES)):
        if p.endswith('_template.txt'):
            short = p.replace('_template.txt', '')
            local['Pye ' + short.replace('_', ' ')] = read_template(
                os.path.join(TEMPLATES, p))

    problems = 0
    for name in sorted(set(local) | set(live)):
        if name not in live:
            print('  MISSING   %-34s built here, not in Instantly' % name[:34])
            problems += 1
            continue
        if name not in local:
            print('  ORPHAN    %-34s in Instantly, nothing builds it' % name[:34])
            problems += 1
            continue
        subject, steps = local[name]
        seqs = live[name].get('sequences') or []
        got = (seqs[0].get('steps') if seqs else []) or []
        if len(got) != len(steps):
            print('  STEPS     %-34s local %d, live %d'
                  % (name[:34], len(steps), len(got)))
            problems += 1
            continue
        bad = []
        for i, (want, have) in enumerate(zip(steps, got), 1):
            v = (have.get('variants') or [{}])[0]
            w_live, w_local = words(v.get('body')), words(want)
            if not w_live:
                bad.append('step %d EMPTY' % i)
            elif w_live != w_local:
                bad.append('step %d differs (%d vs %d chars)'
                           % (i, len(w_local), len(w_live)))
            if i == 1 and (v.get('subject') or '').strip() != subject:
                bad.append('subject: %r vs %r' % (subject, v.get('subject')))
        if bad:
            print('  DIFFERS   %-34s %s' % (name[:34], '; '.join(bad)))
            problems += 1
        else:
            print('  ok        %-34s %d steps, all identical'
                  % (name[:34], len(steps)))
    print('\n  %s' % ('%d campaign(s) need attention' % problems if problems
                      else 'every campaign matches what we built'))
    return problems


# ------------------------------------------------------------ 2. greetings
# Anything before the first separator that is a word rather than a person.
# This is descriptive, not a rule: the point is to SHOW every shape in the
# list so a human can say "that one should not be greeted by name".
PERSONY = re.compile(r'^[a-z]{2,}$')


def check_greetings():
    print()
    print('=' * 72)
    print('2. WHO WE GREET BY NAME, AND ON WHAT ADDRESS')
    print('=' * 72)
    rs = rows()
    named = [r for r in rs if (r.get('first_name') or '').strip()]
    print('  %d send-ready: %d named, %d no-name'
          % (len(rs), len(named), len(rs) - len(named)))

    # every distinct local-part token, and whether rows with it get a greeting
    tok = collections.defaultdict(lambda: [0, 0])     # token -> [named, noname]
    for r in rs:
        local = (r.get('email') or '').split('@')[0].lower()
        parts = [p for p in re.split(r'[-._+0-9]+', local) if p] or [local]
        for p in set(parts):
            tok[p][0 if (r.get('first_name') or '').strip() else 1] += 1

    greeted = sorted(((t, c[0], c[1]) for t, c in tok.items() if c[0] >= 2),
                     key=lambda x: -x[1])
    print()
    print('  Tokens appearing in 2+ GREETED addresses. Anything here that is a')
    print('  department or a group rather than a person is a bug:')
    print()
    print('    %-22s %7s %8s' % ('token in the address', 'greeted', 'no-name'))
    for t, n, nn in greeted[:30]:
        flag = '' if PERSONY.match(t) is None else ''
        print('    %-22s %7d %8d%s' % (t[:22], n, nn, flag))

    # the shared-inbox words, proving none of them is greeted
    import build_master  # noqa: F401  (import only to keep the list in one place)
    shared = {'info', 'hello', 'hi', 'contact', 'admin', 'office', 'team',
              'general', 'reception', 'frontdesk', 'guest', 'catering',
              'events', 'bookings', 'reservations', 'franchise', 'hq',
              'corporate', 'order', 'orders', 'marketing', 'sales', 'press',
              'media', 'eat', 'mail', 'email', 'staff'}
    leaked = [(t, n) for t, n, _ in
              ((t, c[0], c[1]) for t, c in tok.items()) if t in shared and n]
    print()
    if leaked:
        print('  LEAKED: a shared-inbox word on a GREETED row:')
        for t, n in sorted(leaked, key=lambda x: -x[1]):
            print('    %-22s %d rows' % (t, n))
    else:
        print('  No shared-inbox word appears on any greeted row.')

    # and the reverse: names we hold but deliberately do not use
    kept = [r for r in rs if (r.get('name_dropped') or '').strip()
            and not (r.get('first_name') or '').strip()]
    print('  %d rows hold a name we chose not to use; each says why in '
          'name_dropped.' % len(kept))
    return len(leaked)


# -------------------------------------------------------------- 3. samples
def show_samples(n_each=1):
    print()
    print('=' * 72)
    print('3. ONE REAL ROW PER CAMPAIGN, RENDERED')
    print('=' * 72)
    by = collections.defaultdict(list)
    for r in rows():
        variant = 'named' if (r.get('first_name') or '').strip() else 'no-name'
        by[(r['sequence'], variant)].append(r)
    for key in sorted(by):
        seq, variant = key
        for r in by[key][:n_each]:
            print()
            print('-' * 72)
            print('%s  |  %s  |  %s' % (seq, variant, r['email']))
            print('SUBJECT: %s' % r['touch1_subject'])
            print()
            print(r['touch1_body'].split('\n--\n')[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--no-remote', action='store_true')
    ap.add_argument('--greetings', action='store_true')
    ap.add_argument('--samples', action='store_true')
    a = ap.parse_args()
    only = a.greetings or a.samples
    bad = 0
    if not only and not a.no_remote:
        bad += check_remote()
    if not only or a.greetings:
        bad += check_greetings()
    if not only or a.samples:
        show_samples()
    print()
    print('nothing above needs attention' if not bad
          else '%d thing(s) above need attention' % bad)


if __name__ == '__main__':
    main()
