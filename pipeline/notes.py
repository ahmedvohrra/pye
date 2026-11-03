"""The three columns a human owns, and how they survive a rebuild.

Everything else in the workbook is generated: the pipeline runs, master.csv is
rewritten, Pye-master.xlsx is thrown away and built again. That rule is what
stops two versions of the truth existing at once, and it should not change.

But it left nowhere to write down what happened to a contact. "Jegil says skip
this one", "replied, wants a call in November", "this is a franchisor head
office, not an operator" -- all of that had to live in chat, where it is lost
the moment the thread scrolls.

So three columns are carved out as human-owned:

  note_status   one of STATUS, picked from a dropdown in the sheet
  note_owner    who is on it
  note          free text

They are stored in data/notes.csv, keyed by email, and merged back onto every
row on every rebuild. The workbook shows them in amber at the far left of SEND
READY and HELD BACK so it is obvious which columns are yours.

The round trip:

  read_notes.py    workbook -> data/notes.csv   (harvest, runs first)
  build_master.py  data/notes.csv -> master.csv (merge, section 4k)
  build_workbook.py                             (writes them back out)

rebuild.py runs the harvest before anything else for the obvious reason: the
workbook is about to be overwritten, so whatever is typed in it has to be taken
out first.

'do not contact' is not decoration. build_master turns it into a blocked_reason
and sendable() refuses the row, so marking someone in the sheet actually stops
the send.
"""
import csv
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PATH = os.path.join(ROOT, 'data', 'notes.csv')

# Written to the workbook in this order, and read back by these names.
FIELDS = ['note_status', 'note_owner', 'note']

# The dropdown. Kept short on purpose: a free-text status column becomes
# "replied", "Replied", "reply recd" and stops being countable.
STATUS = [
    '',
    'do not contact',      # blocks the row on the next rebuild
    'replied',
    'meeting booked',
    'not interested',
    'wrong person',
    'needs research',
    'Jegil to confirm',
]

BLOCKING_STATUS = 'do not contact'

HEADER = ['email'] + FIELDS + ['updated']


def load():
    """email -> {note_status, note_owner, note}. Empty dict if never written."""
    if not os.path.exists(PATH):
        return {}
    out = {}
    for r in csv.DictReader(open(PATH, encoding='utf-8-sig')):
        e = (r.get('email') or '').strip().lower()
        if not e:
            continue
        keep = {k: (r.get(k) or '').strip() for k in FIELDS}
        if any(keep.values()):
            out[e] = keep
    return out


def save(notes):
    """Write the whole file. `notes` is the same shape load() returns.

    `updated` is only moved forward when the content of that row actually
    changed. Stamping every row on every harvest would make the column useless:
    the point of it is to be able to see which contacts were touched this week.
    """
    import datetime
    today = datetime.date.today().isoformat()
    was, stamp = {}, {}
    if os.path.exists(PATH):
        for r in csv.DictReader(open(PATH, encoding='utf-8-sig')):
            e = (r.get('email') or '').strip().lower()
            was[e] = {k: (r.get(k) or '').strip() for k in FIELDS}
            stamp[e] = (r.get('updated') or '').strip()

    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=HEADER)
        w.writeheader()
        for e in sorted(notes):
            row = dict(notes[e])
            row['email'] = e
            unchanged = was.get(e) == notes[e] and stamp.get(e)
            row['updated'] = stamp[e] if unchanged else today
            w.writerow(row)
    return len(notes)
