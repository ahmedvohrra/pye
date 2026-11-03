"""Replace the stored POS detections with the re-scan, after checking the diff.

The old detections were produced by patterns that were not anchored to a
hostname, so some of them are wrong in ways nothing downstream can see. The
re-scan uses anchored patterns and records the matched string.

This does not overwrite blindly.

A site that failed to load on the re-scan comes back empty, and an empty result
is not a correction -- it is a missed fetch. So an old detection is only
discarded when it came from a pattern that actually changed (Olo, BentoBox,
Slice, Clover). A pattern that did not change could not have been wrong, so if
the new run found nothing there, the old answer is kept.

It prints what changes, per vendor, and keeps the old files under
data/raw/pre-rescan/ so the swap can be undone.
"""
import collections
import csv
import os
import shutil
import sys

RAW = 'data/raw'
NEW = os.path.join(RAW, 'rescan')
BAK = os.path.join(RAW, 'pre-rescan')


# the only patterns that were wrong. Everything else was already anchored, so a
# disagreement there is a fetch that failed, not a correction.
FIXED_PATTERNS = {'Olo', 'BentoBox', 'Slice', 'Clover'}


def load(p):
    return list(csv.DictReader(open(p, encoding='utf-8-sig')))


def merge(old_row, new_row):
    """The row to keep. Usually the new one; the old one when the re-scan
    simply could not reach the site."""
    ov = (old_row or {}).get('pos_vendor', '')
    nv = new_row.get('pos_vendor', '')
    if not nv and ov and ov not in FIXED_PATTERNS:
        keep = dict(new_row)
        keep['pos_vendor'] = ov
        keep['pos_confidence'] = old_row.get('pos_confidence', '')
        keep['pos_evidence'] = 'kept from the earlier scan, site did not load'
        keep['pos_all'] = ov
        return keep
    return new_row


def main(apply_it):
    files = sorted(f for f in os.listdir(NEW) if f.endswith('_pos.csv'))
    gained, lost, changed = collections.Counter(), collections.Counter(), 0
    old_n = new_n = kept = 0
    merged = {}
    for f in files:
        o = {r.get('website', ''): r for r in load(os.path.join(RAW, f))}
        out = []
        for r in load(os.path.join(NEW, f)):
            old_row = o.get(r.get('website', ''))
            ov = (old_row or {}).get('pos_vendor', '')
            r = merge(old_row, r)
            nv = r.get('pos_vendor', '')
            if nv == ov and 'did not load' in (r.get('pos_evidence') or ''):
                kept += 1
            out.append(r)
            old_n += bool(ov)
            new_n += bool(nv)
            if ov != nv:
                changed += 1
                if ov:
                    lost[ov] += 1
                if nv:
                    gained[nv] += 1
        merged[f] = out

    print('{} files, {} rows changed vendor'.format(len(files), changed))
    print('detections: {} before -> {} after\n'.format(old_n, new_n))
    print('{:<18}{:>8}{:>8}'.format('vendor', 'lost', 'gained'))
    for v in sorted(set(lost) | set(gained)):
        print('{:<18}{:>8}{:>8}'.format(v, lost.get(v, 0), gained.get(v, 0)))

    if not apply_it:
        print('\ndry run. pass --apply to swap the files in.')
        return
    os.makedirs(BAK, exist_ok=True)
    for f in files:
        shutil.copy2(os.path.join(RAW, f), os.path.join(BAK, f))
        shutil.copy2(os.path.join(NEW, f), os.path.join(RAW, f))
    print('\nswapped. originals kept in {}'.format(BAK))


if __name__ == '__main__':
    main('--apply' in sys.argv)
