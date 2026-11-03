"""Verify send-ready addresses with MillionVerifier.

Nothing goes out unverified. A bounce rate above a few percent is what burns a
domain, and these addresses were read off websites and franchise filings, so a
share of them are stale by construction.

Results are appended to data/verified.csv as each one lands, and an address
already in that file is never re-checked, so this is resumable and re-running
it costs no credits.

MillionVerifier's verdicts:
  ok          mailbox exists and accepts. Send.
  catch_all   the domain accepts everything, so it cannot be proven either way.
              Common at small restaurants on Google Workspace. Sendable, but
              keep it in its own bucket and watch the bounce rate.
  unknown     the server would not answer in time. Retry later, do not send.
  disposable  throwaway address. Drop.
  invalid     does not exist. Drop.

  python verify_emails.py --probe 200     # spread across the sources first
  python verify_emails.py                 # everything still unverified
  python verify_emails.py --list f.csv    # only the addresses that file names

--list exists for addresses that are not send-ready yet and so would never
be picked up by the normal run. The second contact at a business is held by
the one-per-business rule, which means sendable() is false, which means it
is invisible here, which means its address can never be proven good and it
can never be released. That is circular. --list breaks the circle for a
slice somebody has chosen on purpose.
"""
import csv, os, sys, threading, queue, collections
import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MASTER = os.path.join(ROOT, 'master_with_copy.csv')
OUT = os.path.join(ROOT, 'data', 'verified.csv')
from sendable import sendable
COLS = ['email', 'result', 'subresult', 'role', 'free', 'source', 'sequence']
THREADS = 8


def drop_partial_tail(path):
    """Cut an unterminated last line before appending to it.

    This file is appended to as each verdict lands, which is what makes the run
    resumable. But a run that is killed mid-write leaves a half-written line
    with no newline, and the next run appends straight onto it. That produced
    six junk rows here -- 'dering', 'cations', ' ordering' -- the tail ends of
    sequence names, each one a run that was interrupted.

    They were harmless to the send list, because build_master ignores a row
    with no verdict, but they crashed the summary and they quietly cost a
    credit each: the real address was never recorded, so it looked verified
    and was never re-checked.
    """
    with open(path, 'rb+') as f:
        f.seek(0, os.SEEK_END)
        if f.tell() == 0:
            return
        f.seek(-1, os.SEEK_END)
        if f.read(1) in (b'\n', b'\r'):
            return
        f.seek(0)
        data = f.read()
        cut = data.rfind(b'\n')
        f.seek(0)
        f.truncate(cut + 1 if cut >= 0 else 0)
        print('  dropped a half-written last line from %s'
              % os.path.basename(path), flush=True)


def key():
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('MILLIONVERIFIER_API_KEY='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('MILLIONVERIFIER_API_KEY missing from .env')


def main():
    api = key()
    probe = 0
    if '--probe' in sys.argv:
        probe = int(sys.argv[sys.argv.index('--probe') + 1])

    want = None
    if '--list' in sys.argv:
        src = sys.argv[sys.argv.index('--list') + 1]
        want = {(r.get('email') or '').strip().lower()
                for r in csv.DictReader(open(src, encoding='utf-8-sig'))}
        print('--list %s names %d addresses' % (os.path.basename(src), len(want)))

    master_rows = list(csv.DictReader(open(MASTER, encoding='utf-8-sig')))
    if want is None:
        rows = [r for r in master_rows if sendable(r)]
    else:
        rows = [r for r in master_rows
                if (r.get('email') or '').strip().lower() in want]
        missing = want - {(r.get('email') or '').strip().lower() for r in rows}
        if missing:
            print('%d named addresses are not in the master, skipped'
                  % len(missing))
    done = set()
    if os.path.exists(OUT):
        done = {r['email'] for r in csv.DictReader(open(OUT, encoding='utf-8-sig'))}
    todo = [r for r in rows if r['email'] not in done]

    if probe:
        # even slices of each source, so one bad source shows up here rather
        # than after all 1,369 credits are spent
        by = collections.defaultdict(list)
        for r in todo:
            by[r.get('source')].append(r)
        per = max(1, probe // max(1, len(by)))
        todo = [r for src in sorted(by) for r in by[src][:per]][:probe]

    print('%d send-ready, %d already verified, %d to check'
          % (len(rows), len(done), len(todo)), flush=True)
    if not todo:
        return

    new = not os.path.exists(OUT)
    if not new:
        drop_partial_tail(OUT)
    fh = open(OUT, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction='ignore')
    if new:
        w.writeheader()

    q = queue.Queue()
    for r in todo:
        q.put(r)
    lock = threading.Lock()
    tally = collections.Counter()

    def worker():
        s = requests.Session()
        while True:
            try:
                r = q.get_nowait()
            except queue.Empty:
                return
            try:
                d = s.get('https://api.millionverifier.com/api/v3/',
                          params={'api': api, 'email': r['email'], 'timeout': 20},
                          timeout=40).json()
                row = {'email': r['email'], 'result': d.get('result', 'error'),
                       'subresult': d.get('subresult', ''), 'role': d.get('role', ''),
                       'free': d.get('free', ''), 'source': r.get('source'),
                       'sequence': r.get('sequence')}
            except Exception as e:
                row = {'email': r['email'], 'result': 'error',
                       'subresult': str(e)[:60], 'source': r.get('source'),
                       'sequence': r.get('sequence')}
            with lock:
                w.writerow(row)
                fh.flush()
                tally[row['result']] += 1
                n = sum(tally.values())
                if n % 25 == 0:
                    print('  %d/%d  %s' % (n, len(todo), dict(tally)), flush=True)

    ts = [threading.Thread(target=worker) for _ in range(THREADS)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    fh.close()

    print('\nresult:')
    for k, v in tally.most_common():
        print('  %-12s %4d  %5.1f%%' % (k, v, 100.0 * v / sum(tally.values())))

    if want is not None:
        return
    all_rows = list(csv.DictReader(open(OUT, encoding='utf-8-sig')))
    print('\nby source:')
    per_src = collections.defaultdict(collections.Counter)
    for r in all_rows:
        per_src[r.get('source') or '(unknown)'][r.get('result') or '(none)'] += 1
    for src in sorted(per_src):
        c = per_src[src]
        t = sum(c.values())
        print('  %-16s n=%-5d ok %4.1f%%  catch_all %4.1f%%  invalid %4.1f%%'
              % (src, t, 100.0 * c['ok'] / t, 100.0 * c['catch_all'] / t,
                 100.0 * c['invalid'] / t))


if __name__ == '__main__':
    main()
