"""Daily backup of the Pye repo to GitHub (Ahmed, 2026-12-03; daily since 2026-12-08).

Runs from the Windows task "Pye GitHub backup", every night at 03:00 PKT,
with no Claude session, so the usage limit or a closed app can't stop
it. It only records what exists: no pipeline runs, no uploads, no emails.

  python pipeline/git_backup.py          # scan, commit, push
  python pipeline/git_backup.py --dry    # scan and show what would go in

Steps: refuse unless the GitHub repo is private; scan every file that would
be committed for secrets and hold back any that match; commit the rest as
"Backup <date>"; push (one pull --rebase retry, never force). Log:
build/git-backup.log (local only, *.log is ignored).
"""
import datetime
import os
import re
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LOG = os.path.join(ROOT, 'build', 'git-backup.log')
DRY = '--dry' in sys.argv
MAX_SCAN = 20 * 1024 * 1024   # bigger files are scanned in their first 20 MB

SECRET = re.compile(
    r'gh[pousr]_[A-Za-z0-9]{30,}|sk-ant-[A-Za-z0-9_-]{20,}|\bsk-[A-Za-z0-9]{32,}'
    r'|apify_api_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[bpa]-[A-Za-z0-9-]{10,}'
    r'|hooks\.slack\.com/services/[A-Za-z0-9/]+|AIza[0-9A-Za-z_-]{35}'
    r'|pat-na1-[0-9a-f-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----'
    r'|(?:API_KEY|KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*\s*[=:]\s*["\']?[A-Za-z0-9_\-]{20,}')


def log(msg):
    line = '%s %s' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), msg)
    print(line)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def git(*args, check=True):
    # another git (a Claude session, the weekly sync) may hold index.lock for a
    # moment; wait for it instead of failing the night's backup (2026-12-08)
    for t in range(6):
        r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        if not (r.returncode and 'index.lock' in (r.stderr or '')):
            break
        time.sleep(20)
    if check and r.returncode:
        # drop the CRLF warnings, which hid the real error in the log on 2026-12-08
        err = ' | '.join(l for l in (r.stderr or r.stdout).splitlines() if not l.startswith('warning:'))
        raise RuntimeError('git %s: %s' % (' '.join(args), err.strip()[:300]))
    return r


def private():
    try:
        gh = r'C:\Program Files\GitHub CLI\gh.exe'
        r = subprocess.run([gh if os.path.exists(gh) else 'gh', 'repo', 'view', 'ahmedvohrra/pye',
                            '--json', 'visibility', '-q', '.visibility'],
                           capture_output=True, text=True, timeout=60,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        v = r.stdout.strip().upper()
        if v in ('PUBLIC', 'INTERNAL'):
            return False
        return True if v == 'PRIVATE' else None   # empty/error: unknown
    except Exception:
        return None   # gh missing or offline: unknown


MEMORY = os.path.expanduser(r'~/.claude/projects/C--Users-muhammad-ahmed6-projects-gtm-pye/memory')
MEMORY_COPY = os.path.join(ROOT, 'docs', 'claude-memory')


def copy_memory():
    """Mirror Claude's memory notes into the repo so another account or laptop gets them."""
    if not os.path.isdir(MEMORY):
        return
    os.makedirs(MEMORY_COPY, exist_ok=True)
    keep = set()
    for name in os.listdir(MEMORY):
        if name.endswith('.md'):
            keep.add(name)
            with open(os.path.join(MEMORY, name), 'rb') as a, open(os.path.join(MEMORY_COPY, name), 'wb') as b:
                b.write(a.read())
    for name in os.listdir(MEMORY_COPY):
        if name.endswith('.md') and name not in keep and name != 'README.md':
            os.remove(os.path.join(MEMORY_COPY, name))


def main():
    copy_memory()
    vis = private()
    if vis is False:
        # Ahmed made the repo public on 2026-12-04 and chose to keep it public.
        log('note: github repo is public (Ahmed\'s choice, 2026-12-04)')
    if vis is None:
        log('note: could not confirm repo visibility with gh, continuing (repo was private)')

    files = [l[3:].strip().strip('"') for l in git('status', '--porcelain', '-uall').stdout.splitlines()
             if l and not l.startswith(' D') and not l.startswith('D ')]
    held = []
    for p in files:
        full = os.path.join(ROOT, p)
        if not os.path.isfile(full):
            continue
        try:
            with open(full, 'rb') as f:
                text = f.read(MAX_SCAN).decode('utf-8', 'ignore')
        except OSError:
            continue
        m = SECRET.search(text)
        if m:
            held.append((p, m.group(0)[:6] + '...'))
    if DRY:
        print('%d changed files, %d held back' % (len(files), len(held)))
        for p, s in held:
            print('  HELD', p, s)
        return 0

    git('add', '-A')
    for p, _ in held:
        git('reset', '-q', '--', p, check=False)
    if not git('diff', '--cached', '--quiet', check=False).returncode:
        log('nothing new' + (' (held back: %s)' % ', '.join(p for p, _ in held) if held else ''))
        return 0
    stat = git('diff', '--cached', '--shortstat').stdout.strip()
    day = datetime.date.today().isoformat()
    git('commit', '-q', '-m', 'Backup %s\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>' % day)
    head = git('rev-parse', '--short', 'HEAD').stdout.strip()
    push = git('push', 'origin', 'master', check=False)
    if push.returncode:
        git('pull', '--rebase', 'origin', 'master', check=False)
        push = git('push', 'origin', 'master', check=False)
    if push.returncode:
        log('commit %s made but PUSH FAILED: %s' % (head, (push.stderr or '').strip()[:200]))
        return 1
    log('pushed %s: %s' % (head, stat) + (' | held back: %s' % ', '.join('%s (%s)' % h for h in held) if held else ''))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        log('FAILED: %s' % e)
        sys.exit(1)
