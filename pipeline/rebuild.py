"""Run the whole pipeline in the one order that is correct.

Five scripts have to run in sequence, and the order is not obvious from their
names. Running them by hand has already caused one bad artifact -- a quarantined
review sample kept feeding master.csv because the merge step was re-run and the
steps after it were not.

The order, and why:

  0. read_notes     take the human-typed columns out of the workbook, because
                    step 5 is about to overwrite it
  1. build_master   collect every source into one row per contact
  2. geo_filter     drop non-US rows *before* anything downstream reasons
                    about them, so a UK row cannot win a dedupe group
  3. render_copy    write the actual email onto each surviving row
  4. dedupe_business  one contact per business, losers kept and labelled
  5. build_workbook the ten-tab file a human opens
  6. write_status   regenerate docs/STATUS.md, so no count is ever hand-typed
  7. preflight      check every row that would be sent, and say so out loud

Steps 2-4 each read the previous file and write the same one, so the chain is
linear and a failure stops it rather than half-updating the workbook.

  python rebuild.py            normal rebuild
  python rebuild.py --resolve  also fetch sites for rows of unknown country
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
MASTER = os.path.join(ROOT, 'master.csv')
COPY = os.path.join(ROOT, 'master_with_copy.csv')
BOOK = os.path.join(ROOT, 'Pye-master.xlsx')


def run(label, script, args):
    print('\n' + '=' * 62)
    print(label)
    print('=' * 62)
    cmd = [sys.executable, os.path.join(HERE, script)] + args
    r = subprocess.run(cmd, cwd=HERE)
    if r.returncode:
        sys.exit('\nFAILED at {}. Nothing after this ran, so the workbook is '
                 'still the last good one.'.format(script))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--resolve', action='store_true',
                    help='fetch websites to settle rows of unknown country')
    a = ap.parse_args()

    # 0 first, always. The workbook is the only place note_status, note_owner
    # and note exist, and step 5 deletes and rewrites it. Harvesting afterwards
    # would harvest the file we just generated, which is empty of new edits.
    run('0/7  rescue anything typed into the workbook', 'read_notes.py', [BOOK])

    run('1/7  merge every source', 'build_master.py', ['-o', MASTER])
    run('2/7  drop what is not a US restaurant', 'geo_filter.py',
        [MASTER, '-o', MASTER] + (['--resolve'] if a.resolve else []))
    run('3/7  write the email onto each row', 'render_copy.py',
        [MASTER, '-o', COPY])
    run('4/7  one contact per business', 'dedupe_business.py',
        [COPY, '-o', COPY])
    run("4b   apply Jegil's ICP rule", 'icp_rule.py', [COPY, '-o', COPY])
    run('5/7  build the workbook', 'build_workbook.py', [COPY, '-o', BOOK])
    run('6/7  write the status page', 'write_status.py',
        [COPY, '-o', os.path.join(ROOT, 'docs', 'STATUS.md')])

    # preflight runs last and its failure does not stop anything, because
    # everything is already written by this point. It fails loudly instead: the
    # workbook is still worth having while you go and look at what it found.
    print()
    print('=' * 62)
    print('7/7  check what would actually go out')
    print('=' * 62)
    bad = subprocess.run([sys.executable, os.path.join(HERE, 'preflight.py'),
                          COPY], cwd=HERE).returncode

    print('\n' + '=' * 62)
    print('done ->', BOOK)
    if bad:
        print()
        print('PREFLIGHT FAILED. The files above are built, but do not send')
        print('from them until the checks above pass.')


if __name__ == '__main__':
    main()
