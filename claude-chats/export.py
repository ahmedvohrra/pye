"""Copy this laptop's Pye Claude Code chats into claude-chats/chats/, gzipped,
with every .env value and common token shapes replaced by [REDACTED:NAME].

    python claude-chats/export.py                 # pye folder at ~/projects/gtm/pye
    python claude-chats/export.py --extra <dir>   # also take chats from another
                                                  # ~/.claude/projects folder

A chat already in the backup is replaced only when this laptop's copy is bigger
(it was continued here). restore.py puts them back on the next laptop.
"""
import glob, gzip, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PYE = os.path.dirname(HERE)
CHATS = os.path.join(HERE, 'chats')
src_dirs = [os.path.join(os.path.expanduser('~'), '.claude', 'projects', re.sub(r'[^A-Za-z0-9]', '-', PYE))]
if '--extra' in sys.argv:
    src_dirs.append(sys.argv[sys.argv.index('--extra') + 1])

secrets = []
for env in glob.glob(os.path.join(PYE, '**', '.env'), recursive=True):
    for line in open(env, encoding='utf-8', errors='ignore'):
        m = re.match(r'\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)', line)
        if m:
            v = m.group(2).strip().strip('"').strip("'")
            if len(v) >= 8:
                secrets.append((v, m.group(1)))
secrets.sort(key=lambda s: -len(s[0]))
PATTERNS = [
    (re.compile(r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}'), 'JWT'),
    (re.compile(r'\b(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[abp]-[A-Za-z0-9-]{10,}|pat-[a-z0-9]{2,4}-[a-f0-9-]{30,}|AKIA[A-Z0-9]{16})'), 'TOKEN'),
]

def clean(text):
    for v, name in secrets:
        if v in text:
            text = text.replace(v, f'[REDACTED:{name}]')
    for rx, name in PATTERNS:
        text = rx.sub(f'[REDACTED:{name}]', text)
    return text

existing = {}
for g in glob.glob(os.path.join(CHATS, '*', '**', '*.jsonl.gz'), recursive=True):
    existing[os.path.relpath(g, CHATS).split(os.sep, 1)[1]] = g

added = updated = same = 0
for src in src_dirs:
    for f in glob.glob(os.path.join(src, '**', '*.jsonl'), recursive=True):
        inner = os.path.relpath(f, src) + '.gz'
        data = clean(open(f, encoding='utf-8', errors='replace').read()).encode('utf-8')
        if inner in existing:
            with gzip.open(existing[inner], 'rb') as old:
                if len(old.read()) >= len(data):
                    same += 1
                    continue
            out = existing[inner]
            updated += 1
        else:
            out = os.path.join(CHATS, os.path.basename(src_dirs[0]), inner)
            added += 1
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with gzip.GzipFile(out, 'wb', mtime=0) as z:
            z.write(data)

print(f'added {added}, updated {updated}, unchanged {same}, secrets checked {len(secrets)}')
