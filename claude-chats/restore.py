"""Put the Pye Claude Code chats and memory back where Claude Code looks for them.

    python restore.py                      # pye folder at ~/projects/gtm/pye
    python restore.py "D:/work/pye"        # pye folder somewhere else

Claude Code keeps chats in ~/.claude/projects/<folder name with every
non-letter/digit turned into '-'>/<session id>.jsonl. This unpacks every chat
in chats/ into that folder for the given pye path, and copies the memory notes
from <pye>/docs/claude-memory into its memory/ subfolder. It never overwrites
a file that is already there. Secrets were replaced with [REDACTED:NAME]
before upload; the real keys live only in the .env files.
"""
import glob, gzip, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
pye = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/projects/gtm/pye'))
target = os.path.join(os.path.expanduser('~'), '.claude', 'projects', re.sub(r'[^A-Za-z0-9]', '-', pye))
os.makedirs(target, exist_ok=True)

made = kept = 0
for g in glob.glob(os.path.join(HERE, 'chats', '*', '**', '*.jsonl.gz'), recursive=True):
    inner = os.path.relpath(g, os.path.join(HERE, 'chats')).split(os.sep, 1)[1]
    out = os.path.join(target, inner[:-3])
    if os.path.exists(out):
        kept += 1
        continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with gzip.open(g, 'rb') as src, open(out, 'wb') as dst:
        shutil.copyfileobj(src, dst)
    made += 1

mem_src = os.path.join(pye, 'docs', 'claude-memory')
mem_dst = os.path.join(target, 'memory')
mem = 0
if os.path.isdir(mem_src):
    os.makedirs(mem_dst, exist_ok=True)
    for f in glob.glob(os.path.join(mem_src, '*.md')):
        d = os.path.join(mem_dst, os.path.basename(f))
        if not os.path.exists(d):
            shutil.copy2(f, d)
            mem += 1

print(f'chats restored {made}, already there {kept}, memory notes copied {mem}')
print(f'chat folder: {target}')
