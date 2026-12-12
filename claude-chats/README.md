# Pye Claude Code chats

Every Claude Code chat from the Pye project, up to 12 Dec 2026, gzipped
(321 files). Keys and tokens were replaced with `[REDACTED:NAME]` before
upload. The real keys live only in the `.env` files, which are never committed.

To restore on any account or laptop, from the pye folder:

```
git pull
python claude-chats/restore.py
```

It puts the chats where Claude Code looks for them and copies the memory notes
from `docs/claude-memory/`. It never overwrites a file that is already there.
Then `claude --resume` in the pye folder lists the old chats.
