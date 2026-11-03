"""Write Instantly-ready files: one lead CSV + one campaign template per campaign.

Why templates with variables, not the full rendered body in a variable: the
body has paragraph breaks, and a variable's line breaks are not guaranteed to
survive Instantly's HTML editor. Template text pasted into the editor keeps its
paragraphs; only short single-line values go through variables.

Why named and no-name are separate campaigns: Instantly has no fallback syntax
for an empty variable, so "Hi {{Greet}}," would send "Hi ," to an info@ inbox.

Variables are all custom columns (Greet, Restaurant, POS...), never Instantly's
built-ins. Instantly's help says custom names are case-sensitive and must not
resemble the predefined ones, and this avoids depending on how it spells its
own. Email / First Name / Last Name / Company Name are still included so the
lead view in Instantly is readable.

Every row is checked: its variables are put back into the template, and the
result must equal the copy render_copy.py wrote. A mismatch stops the export.

  python export_instantly.py
"""
import csv, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_copy as R

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'build', 'instantly')
from sendable import sendable
VAR = {'first_name': 'Greet', 'restaurant': 'Restaurant', 'pos_vendor': 'POS',
       'pos_vendor_l': 'POSLower', 'city': 'City', 'city_l': 'CityLower',
       'h_where': 'Where',
       # The proof sentence varies by row: 148 Dunkin' franchisees get the
       # Meadowlands line and everyone else gets 30 Burgers. A per-lead column
       # keeps that in one campaign instead of splitting Dunkin' out, and
       # render_copy.proof_for decides which, so the two never disagree.
       'proof': 'Proof',
       # The state the franchise filing named, as " in Virginia", on the 220
       # of 282 D rows that have one. See OPTIONAL below: it is the one merge
       # field allowed to be blank.
       'd_where': 'NewLocation',
       # 'a' or 'an', decided per row from the brand's first letter, so D and
       # CS do not open with "for a Angry Crab Shack location".
       'd_article': 'Article'}

# Every other merge field must be filled on every row, because a blank one
# sends "your  setup" or "Hi ,". d_where is different: the sentence reads
# correctly either way, "a new Dunkin' in Virginia" or "a new Dunkin'", so a
# missing state removes the clause instead of leaving a hole. Nothing else
# belongs in here without that property.
OPTIONAL = {'NewLocation'}
# Keyed on the part before the ' - ', not the first letter, so the two arms of
# the E split test get their own campaigns instead of overwriting each other.
SHORT = {'D': 'D-opening', 'E': 'E-pos', 'F': 'F-marketplace',
         'G': 'G-own-ordering', 'H': 'H-multi-location',
         'CS': 'CS-cold-stone',
         'SO': 'SO-spoton-skytab'}


def to_instantly(tmpl):
    # (?<!\{) and (?!\}) leave {{sendingAccountFirstName}} alone. Without
    # them it came back out as {{{sendingAccountFirstName}}} (2026-10-10).
    return re.sub(r'(?<!\{)\{(\w+)\}(?!\})',
                  lambda m: '{{%s}}' % VAR.get(m.group(1), m.group(1)), tmpl)


def values(row):
    ctx = R.Safe(row)
    return {VAR[k]: R.fill('{%s}' % k, row) for k in VAR}


rows = [r for r in csv.DictReader(open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig'))
        if sendable(r)]

os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    os.remove(os.path.join(OUT, f))

groups = collections.defaultdict(list)
for r in rows:
    groups[(r['sequence'], r['copy_variant'])].append(r)

bad, summary = 0, []
for (seqname, variant), grp in sorted(groups.items()):
    seq = R.SEQUENCES[seqname]
    if any(isinstance(t, dict) for t in seq['touches']):
        sys.exit('%s has a single/multi touch; split by band before exporting' % seqname)
    used = set(re.findall(r'\{(\w+)\}', seq['subject'] + ''.join(seq['touches'])
                          + (seq['greeting'] if variant == 'named' else '')))
    # A field the copy uses but VAR does not name gets no column in the leads
    # CSV, and Instantly then sends the placeholder itself. h_where did exactly
    # that on 2026-09-24: the template read "{{h_where}}" and the round-trip
    # check below passed, because it compares rendered copy and never looks at
    # the columns. Fail loudly instead.
    missing = sorted(used - set(VAR))
    if missing:
        sys.exit('%s uses %s, which VAR does not map to a column. Add it to VAR '
                 'or the send goes out with the placeholder in it.'
                 % (seqname, ', '.join('{%s}' % m for m in missing)))
    cols = [VAR[k] for k in VAR if k in used]
    steps = []
    for i, t in enumerate(seq['touches'], 1):
        # Both variants greet now. The named one merges a first name; the
        # no-name one carries a fixed "Hi there,", so it needs no column and
        # cannot produce "Hi ," if a field is ever missing.
        if i == 1:
            g = seq['greeting'] if variant == 'named' else R.GREETING_NO_NAME
            body = g + '\n\n' + t
        else:
            body = t
        # Body only. SIGNOFF and FOOTER go on AFTER fill(), the same order
        # render_copy uses, because fill() is format_map and format_map
        # collapses {{x}} to {x}. Filling the signoff turned
        # {{sendingAccountFirstName}} into {sendingAccountFirstName} and
        # mismatched all 1,300 rows against the master (2026-10-10).
        steps.append(body)

    for r in grp:
        v = values(r)
        want = [r['touch%d_body' % i] for i in range(1, 5)]
        got = [R.fill(s, r) + R.SIGNOFF + R.FOOTER for s in steps]
        if got != want or R.fill(seq['subject'], r) != r['touch1_subject']:
            bad += 1
            print('MISMATCH', r['email'])
        for c in cols:
            if not v[c].strip() and c not in OPTIONAL:
                bad += 1
                print('EMPTY %s for %s' % (c, r['email']))

    name = '%s_%s' % (SHORT[seqname.split(' - ')[0]], variant)
    with open(os.path.join(OUT, name + '_leads.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['Email', 'First Name', 'Last Name', 'Company Name', 'State'] + cols)
        for r in sorted(grp, key=lambda x: x['email']):
            v = values(r)
            w.writerow([r['email'], r['first_name'], r['last_name'], v['Restaurant'], r['state']]
                       + [v[c] for c in cols])
    with open(os.path.join(OUT, name + '_template.txt'), 'w', encoding='utf-8') as fh:
        fh.write('CAMPAIGN: %s  (%d leads)\n' % (name, len(grp)))
        fh.write('Paste each step into Instantly. Delays: step 2 +3 days, step 3 +4 days, step 4 +7 days.\n')
        fh.write('Steps 2-4: leave the subject EMPTY so they send as replies in the same thread.\n\n')
        fh.write('SUBJECT: %s\n\n' % to_instantly(seq['subject']))
        for i, s in enumerate(steps, 1):
            fh.write('----- STEP %d -----\n%s\n\n' % (i, to_instantly(s) + R.SIGNOFF + R.FOOTER))
    summary.append((name, len(grp)))

print('\n'.join('  %-30s %4d leads' % x for x in summary))
print('total %d leads in %d campaigns | problems: %d -> %s' % (sum(n for _, n in summary), len(summary), bad, OUT))
sys.exit(1 if bad else 0)
