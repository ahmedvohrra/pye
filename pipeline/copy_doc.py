"""Write the live copy out as a document, generated from the code that sends it.

The Google Doc went stale twice, because it was maintained by hand while the
copy lived in render_copy.py. Anything a human retypes drifts. This reads the
sequences straight out of the module and the counts straight out of the build,
so the document cannot disagree with what goes in the post.

Run it after every rebuild, and paste the result into the Doc.

  python copy_doc.py
  python copy_doc.py -o ../docs/drafts/COPY-v3-for-the-doc.md
"""
import argparse
import collections
import csv
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from sendable import sendable                                # noqa: E402
import render_copy as R                                      # noqa: E402

# The live five, biggest first. A sequence absent from here is not being sent,
# which is the only reason A, B and C do not appear in the document.
# Hand-typed, and therefore the thing most likely to go stale: on
# 2026-10-21 it still listed five sequences while the build had seven,
# so Cold Stone (73 leads) and the SpotOn/SkyTab source (47 leads) were
# both live and both invisible in the document Jegil reviews.
#
# The order is curated, biggest segment first, so it stays a list rather
# than becoming alphabetical. The assert below is what makes forgetting
# loud instead of silent.
ORDER = ['H - they run several locations',
         'E - we can see their POS',
         'D - opening a location',
         'G - they pay for their own ordering',
         'SO - found by their POS',
         'CS - Cold Stone',
         'F - they use a delivery marketplace']

# Written and readable, but not being sent. They appear in the document under
# their own heading so Jegil can see what exists without thinking it is live.
# The build's source keys, in the words the document should use.
SOURCE_NAME = {
    'osm_discovery': 'OpenStreetMap, operators whose 3-15 stores share a site',
    'leads_finder': 'Named owners at those OSM operators, via Apify Leads Finder',
    'liquor_licence': 'State liquor licence data (NY, TX, CO), grouped into operators',
    'our_scrape': "City licence records plus the restaurant's own site",
    'littrell': "Littrell's Brizo export, re-cleaned",
    'fdd': 'Franchise filings, Item 20',
    'pos_storefront': 'SkyTab and SpotOn online storefronts (Wayback) plus an OSM POS sweep',
    'sd_permits': 'San Diego County food permits, owner email on the permit',
    'prospeo': 'Prospeo people search (free trial), units checked by hand',
}

NOT_LIVE = ['A - hiring counter staff',
            'B - reviews mention the wait',
            'B - reviews mention the wait (online orders)',
            'B - reviews mention inconsistent service',
            'C - reviews mention order accuracy']

TRIGGER = {'H': 'Runs 3+ locations, POS not visible',
           'E': 'POS detected on their own site',
           'D': 'Signed in a filing, not yet open',
           'G': 'Pays monthly for its own ordering',
           'F': 'Uses a delivery marketplace',
           'SO': 'Runs SpotOn or SkyTab, any size',
           'CS': 'Cold Stone franchisee, signed not yet open'}

# What render_copy fills per row -> what Instantly calls it in the template.
FIELDS = {'restaurant': '{{Restaurant}}', 'pos_vendor': '{{POS}}',
          'h_where': '{{Where}}', 'first_name': '{{Greet}}',
          'city_l': '{{City}}',
          # The state the franchise filing named, as " in Virginia", on the
          # 220 of 282 D rows that have one. Shown as a token here because
          # that is what Instantly receives; the clause simply disappears on
          # the rows with no state rather than being guessed at.
          'd_where': '{{NewLocation}}'}

# Not a merge field in the sent mail: render_copy picks the sentence per row
# and Instantly never sees a token. The document shows the line that 1,122 of
# the 1,270 rows get, and the note under sequence D covers the other 148.
LITERALS = {'proof': None}       # filled from render_copy at import time


def n(v):
    """A count as a reader writes it."""
    return '{:,}'.format(int(v))


def tokens(text):
    for k, v in FIELDS.items():
        text = text.replace('{%s}' % k, v)
    for k, v in LITERALS.items():
        text = text.replace('{%s}' % k, v if v else getattr(R, k.upper()))
    return text


# Ours are single braces and must all be gone by now; Instantly's are double
# and are supposed to survive. Same rule as render_copy's _HOLE check, applied
# to the document, because the document is read by the client.
_LEFTOVER = re.compile(r'(?<!\{)\{(\w+)\}(?!\})')


def assert_resolved(lines):
    holes = sorted({m for ln in lines for m in _LEFTOVER.findall(ln)})
    if holes:
        raise SystemExit(
            'unresolved token(s) in the document: %s\n'
            'add them to FIELDS or LITERALS in copy_doc.py'
            % ', '.join('{%s}' % h for h in holes))


def paragraphs(body):
    """Touch bodies are strings, except where a sequence varies by operator
    size, where it is {'multi': ..., 'single': ...}. Show the multi wording
    and say so, rather than dumping a dict into the document."""
    note = ''
    if isinstance(body, dict):
        note = ' *(wording below is the multi-location variant)*'
        body = body['multi']
    return tokens(body).split('\n\n'), note


def sequence_block(w, title, spec, hashes, suffix=''):
    w('%s %s%s' % (hashes, title, suffix))
    w('')
    w('**Subject:** *%s*' % tokens(spec['subject']))
    w('')
    for i, body in enumerate(spec['touches'], 1):
        paras, note = paragraphs(body)
        w('**Touch %d**%s' % (i, note))
        w('')
        if i == 1:
            w('Hi {{Greet}},  *(named campaign only)*')
            w('')
        for para in paras:
            w(para)
            w('')


def footer_block(w):
    w('Every touch then carries:')
    w('')
    w('> Best,')
    w('> {{sendingAccountFirstName}}')
    w('>')
    w('> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216')
    w('>  ' + R.FOOTER.strip().split(chr(10))[-1])
    w('')


def header_sections(w, rows, all_rows, count, named):
    """Everything above the copy: where the list came from, what was verified,
    how it sends, and what is still owed by Jegil."""
    import collections as _c
    # A sequence with named rows runs as two campaigns, one greeting by name
    # and one with no greeting; with no named rows it runs as one. So the
    # campaign count is not the sequence count and the two are not
    # interchangeable: the 180/day limit is per CAMPAIGN.
    live_seqs = [s for s in ORDER if count[s]]
    n_campaigns = sum(2 if named[s] else 1 for s in live_seqs)
    n_named = sum(named.values())
    states = len({r.get('state') for r in rows if (r.get('state') or '').strip()})
    by_src = _c.Counter(r.get('source') or 'other' for r in rows)

    w('## The list')
    w('')
    w('**%s send-ready leads, %d states.** %s carry a named contact.'
      % (n(len(rows)), states, n(n_named)))
    w('')
    w('| Source | Leads |')
    w('|---|---:|')
    for k, cnt in by_src.most_common():
        w('| %s | %s |' % (SOURCE_NAME.get(k, k), n(cnt)))
    w('')
    w('%s rows were built in total. The %s above are what survives every '
      'filter: US restaurants only, one contact per business, inside '
      "Jegil's ICP, address verified, and not already in HubSpot."
      % (n(len(all_rows)), n(len(rows))))
    w('')

    w('## The sequences')
    w('')
    w('%d sequences are live. Each runs as two campaigns, one that greets '
      'by name and '
      'one with no greeting at all, though a sequence with no named rows '
      'runs as one.' % sum(1 for s in ORDER if count[s]))
    w('')
    w('| | Leads | Greeted by name | No greeting | Trigger |')
    w('|---|---:|---:|---:|---|')
    for seq in ORDER:
        k = seq[:2].strip()
        w('| %s | %d | %d | %d | %s |'
          % (k, count[seq], named[seq], count[seq] - named[seq], TRIGGER[k]))
    w('')
    w('E2 was retired on 8 October. It existed to test whether cash at the '
      'kiosk was worth saying out loud; Jegil confirmed it is, so the test '
      'had its answer and its leads folded back into E.')
    w('')

    w('## Verified')
    w('')
    ver = _c.Counter(r.get('verified_status') or 'not run' for r in all_rows)
    checked = sum(n for k, n in ver.items() if k != 'not run')
    removed = ver.get('invalid', 0) + ver.get('unknown', 0)
    w('%s addresses went through MillionVerifier and **%d were removed**, '
      '%d invalid and %d that came back unknown.'
      % (n(checked), removed, ver.get('invalid', 0), ver.get('unknown', 0)))
    w('')
    live = _c.Counter(r.get('verified_status') or 'not run' for r in rows)
    w('Of the %s going out: %d verified good, %d on catch-all domains, '
      '%d not verified.' % (n(len(rows)), live.get('ok', 0),
                            live.get('catch_all', 0), live.get('not run', 0)))
    w('')
    # Written when a third of the list was catch-all. The paragraph only
    # earns its place while there are some: at zero it read "That is 0 of
    # the list and no amount of checking settles it", which explains a
    # problem the list no longer has.
    if live.get('catch_all', 0):
        w('A catch-all domain accepts every address, so a verifier cannot '
          'tell a real mailbox from a dead one. That is %d of the list and '
          'no amount of checking settles it. The pilot settles it: send a '
          'small batch first and read the bounce rate before the rest goes '
          'out.' % live['catch_all'])
        w('')

    w('## Sending')
    w('')
    w('Nine mailboxes across getpye, trypye and pyekiosks, all at warmup 100. '
      'Each mailbox is capped at 30 a day in Instantly, so **270 a day** '
      'across every campaign put together.')
    w('')
    w('Each campaign also carries its own 180/day limit, which never binds: '
      '%d campaigns at 180 would be %s, and the nine mailboxes run out '
      % (n_campaigns, n(n_campaigns * 180)) +
      'at 270 first. %s first touches therefore take about %d send days, and '
      'all four touches about %d.'
      % (n(len(rows)), -(-len(rows) // 270), -(-len(rows) * 4 // 270)))
    w('')
    w('Monday to Thursday, 10:00-11:30 America/Detroit. Delays between '
      'touches are +3, +4 and +7 days, and touches 2-4 carry an empty subject '
      'so they send as replies in the same thread.')
    w('')
    w('- **Open and link tracking are off.** A tracking pixel and rewritten '
      'links cost inbox placement, and the only link we send sits in touch 3.')
    w('- **Plain text, not HTML.** It lands better and matches how the copy '
      'reads.')
    w('- **One reply stops the whole company**, not just that person.')
    w('- **Replies land in a unibox inside Instantly**, not in '
      'jegil@mypyepos.com. Answer them there. Replying from your own inbox '
      'sends the prospect a mail from a different domain than the one that '
      'wrote to them, and the follow-ups keep going to someone who already '
      'answered.')
    w('')

    w('## From you')
    w('')
    w('Answered, and already in the copy:')
    w('')
    w('- **The booking link** is https://meetings.hubspot.com/jegil, in touch '
      '3 of every sequence.')
    w('- **A customer we can name** is 30 Burgers, seventeen restaurants, '
      'which is the proof line in %s of the %s emails.'
      % (n(len(rows) - sum(1 for r in rows
                           if R.PROOF_DUNKIN in (r.get('touch1_body') or ''))),
         n(len(rows))))
    w('- **Dunkin\'** gets its own proof line on the %d Dunkin\' rows, '
      'naming the kiosk at Meadowlands Racetrack. It deliberately does not '
      'say Dunkin\' uses Pye, because Pye is not an approved Dunkin\' '
      'vendor yet.' % sum(1 for r in rows
                          if R.PROOF_DUNKIN in (r.get('touch1_body') or '')))
    w('')
    w('Still needed:')
    w('')
    w('1. **Who answers replies, and how fast.** They land in the US morning. '
      'Open since 13 September and it is the one thing that cannot be built '
      'around: a positive reply with nobody on it is a wasted lead.')
    w('2. **Is Pye an approved Cold Stone vendor?** %d leads turn on it. Cold '
      % count['CS - Cold Stone'] +
      "Stone's filing requires equipment from an approved supplier and "
      "payments through the franchisor's own processor, which is the harder "
      'of the two clauses.')
    # The POS email is E, and SO reuses E's copy verbatim (render_copy
    # aliases them), so approving E approved both. Everything else is
    # unread, and that is what the sign-off is asking for.
    approved = ('E - we can see their POS', 'SO - found by their POS')
    unread = [s for s in live_seqs if s not in approved]
    w('3. **Sign-off on the %d sequences you have not read.** You approved '
      'the POS email, which E and SO both send. H is the biggest of the rest '
      'at %d leads.'
      % (len(unread), count['H - they run several locations']))
    w('4. **What counts as a qualified meeting**, so replies can be sorted '
      'without guessing.')
    w('5. **Warranty, hardware upgrades, menu setup, ongoing support: are any '
      'included?** Competitors charge $1,500-$5,000 upfront per kiosk and '
      'most require switching payment processor. If any of those are yes they '
      'are the strongest thing we have after free hardware, and they belong '
      'in touch 2. Nothing goes in until you confirm it.')
    w('6. **Is 30 Burgers on SkyTab?** It changes nothing above, where the '
      'proof line names no POS, but it decides what we can say to the %d '
      'SkyTab operators on the list.'
      % sum(1 for r in rows if r.get('pos_vendor') == 'SkyTab'))
    w('')


def doc_section(rows, count, named, built, all_rows=None):
    """The shape the Google Doc wants: an H2 per section, an H3 per sequence,
    replacing everything from the old "Live copy" heading to the end. The
    document's own H1 and the sections above it are left alone."""
    o = []
    w = o.append
    n_named = sum(named.values())

    if all_rows is not None:
        header_sections(w, rows, all_rows, count, named)

    w('## Live copy, as built %s' % built)
    w('')
    w('**%s send-ready leads, %d campaigns.** Fields in double braces are '
      'filled per lead by Instantly.'
      % (n(len(rows)), sum((2 if named[s] else 1) for s in ORDER if count[s])))
    w('')
    w('Every sequence is 4 touches. Touches 2-4 send as replies in the same '
      'thread, empty subject. Delays: +3, +4, +7 days. Sending Mon-Thu, '
      '10:00-11:30 Detroit.')
    w('')
    w('Each sequence runs as two campaigns: one that greets by name and one '
      'with no greeting at all, which opens on the observation instead. '
      '**%s of the %s rows take the no-name copy**, because the name we hold '
      'is not usable, the address is a shared inbox, or the address does not '
      'corroborate the name.' % (n(len(rows) - n_named), n(len(rows))))
    w('')
    w('| | Leads | Greeted by name | No greeting | Trigger |')
    w('|---|---:|---:|---:|---|')
    for s in ORDER:
        k = s[:2].strip()
        w('| %s | %d | %d | %d | %s |'
          % (k, count[s], named[s], count[s] - named[s], TRIGGER[k]))
    w('')

    for s in ORDER:
        sequence_block(w, s, R.SEQUENCES[s], '###', ' (%d leads)' % count[s])
        if s.startswith('D'):
            n_dk = sum(1 for r in rows
                       if R.PROOF_DUNKIN in (r.get('touch1_body') or ''))
            w('**%d of these %d are Dunkin\' franchisees** and get a '
              'different proof line: "%s" It names where one kiosk is rather '
              'than saying Dunkin\' uses Pye, because Pye is not an approved '
              'Dunkin\' vendor yet.' % (n_dk, count[s], R.PROOF_DUNKIN))
            w('')
        footer_block(w)

    w('### Notes on what is deliberate')
    w('')
    w('- **The signature is a variable, not a name.** The nine mailboxes '
      'belong to three people, so two thirds of every send leaves from '
      "Littrell's or Rodrigo's address. Instantly fills in whoever "
      'actually sent it.')
    w('- **No links in touch 1.** The landing page and the booking link both '
      'sit in touch 3. A link in a first cold email from a domain registered '
      'on 11 September is the most expensive thing we could add.')
    w('- **The scarcity line appears once**, at the end of touch 1. Repeating '
      'it on all four touches is what makes a sequence read as a blast.')
    w('- **Touch 2 answers what the catch is** on free hardware, in every '
      'sequence. Touch 1 does not, because the reader has not asked yet.')
    w('')

    w('## Written, but NOT LIVE')
    w('')
    w('These are built and readable but **nothing in this section is being '
      'sent.** Each needs a signal we do not collect yet: open counter roles '
      'for A, and recent review text for B and C.')
    w('')
    for s in NOT_LIVE:
        sequence_block(w, s, R.SEQUENCES[s], '###')
        footer_block(w)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--out', default=None)
    ap.add_argument('--doc-section', action='store_true',
                    help='emit the Google Doc replacement section instead')
    ap.add_argument('--full-doc', action='store_true',
                    help='the whole document, header sections included')
    ap.add_argument('--built', default='10 October 2026',
                    help='the date the live copy was built')
    a = ap.parse_args()
    if a.out is None:
        name = 'COPY-v3-for-the-doc.md'
        if a.full_doc:
            name = 'COPY-full-doc.md'
        elif a.doc_section:
            name = 'COPY-doc-section.md'
        a.out = os.path.join(ROOT, 'docs', 'drafts', name)

    all_rows = list(csv.DictReader(
        open(os.path.join(ROOT, 'master_with_copy.csv'), encoding='utf-8-sig')))
    rows = [r for r in all_rows if sendable(r)]
    count = collections.Counter(r['sequence'] for r in rows)

    # A sequence that is sending and not in ORDER is copy nobody reviews.
    # That is how Cold Stone and the SpotOn/SkyTab source both went live
    # while the document Jegil reads still described five sequences. Fail
    # here rather than quietly writing a document that is missing a segment.
    missing = sorted(s for s in count if s not in ORDER)
    if missing:
        raise SystemExit(
            'these sequences have send-ready leads but are not in ORDER, so '
            'they would be left out of the document:\n  %s\nAdd them to '
            'ORDER in copy_doc.py.' % '\n  '.join(
                '%s (%d leads)' % (s, count[s]) for s in missing))
    named = collections.Counter(r['sequence'] for r in rows
                                if (r.get('first_name') or '').strip())
    n_named = sum(named.values())

    if a.doc_section or a.full_doc:
        o = doc_section(rows, count, named, a.built,
                        all_rows if a.full_doc else None)
        assert_resolved(o)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        io.open(a.out, 'w', encoding='utf-8',
                newline='\r\n').write('\n'.join(o) + '\n')
        print('%d lines -> %s' % (len(o), a.out))
        print('%d send-ready, %d greeted, %d no greeting'
              % (len(rows), n_named, len(rows) - n_named))
        return

    o = []
    w = o.append
    w('# Pye Outbound: Email Copy v3')
    w('')
    w('Generated from the code that sends it, not retyped. Regenerate with')
    w('`python pipeline/copy_doc.py` after any copy change.')
    w('')
    w('This replaces everything under "Live copy, as built 26 September 2026".')
    w('')
    w('**%d send-ready leads, %d campaigns.** Every sequence is 4 touches.'
      % (len(rows), len(ORDER) * 2))
    w('Touches 2-4 send as replies in the same thread, empty subject.')
    w('Delays: +3, +4, +7 days. Sending Mon-Thu, 10:00-11:30 Detroit.')
    w('')
    w('## Named and no-name')
    w('')
    w('Each sequence runs as two campaigns. The no-name one has no greeting at')
    w('all and opens on the observation instead. **%d of the %d rows take it.**'
      % (len(rows) - n_named, len(rows)))
    w('')
    w('Three separate rules send a row to the no-name copy, and each was written')
    w('after finding a real email about to go to a real person with the wrong')
    w('name on it:')
    w('')
    w('1. **It is not a usable name.** "Hi CA", "Hi RTF", "Hi Palak AZ": state')
    w('   codes and fragments pulled out of franchise filings.')
    w('2. **It is a shared inbox.** A person\'s name on `catering@` or `info@`')
    w('   reads as a mailmerge the moment it lands, because whoever opens that')
    w('   inbox probably is not them.')
    w('3. **The address does not corroborate the name.** `chris@everydaycoffee`')
    w('   was going to be greeted "Jennifer", `gillian.goodman@loves.com` as')
    w('   "Joe". The rule asks for four letters of the first or last name')
    w('   somewhere in the address.')
    w('')
    w('## The sequences')
    w('')
    w('| | Leads | Greeted by name | No greeting | Trigger |')
    w('|---|---:|---:|---:|---|')
    for s in ORDER:
        k = s[:2].strip()
        w('| %s | %d | %d | %d | %s |'
          % (k, count[s], named[s], count[s] - named[s], TRIGGER[k]))
    w('')
    w('---')
    w('')

    for s in ORDER:
        spec = R.SEQUENCES[s]
        w('## %s (%d leads)' % (s, count[s]))
        w('')
        w('**Subject:** *%s*' % tokens(spec['subject']))
        w('')
        for i, body in enumerate(spec['touches'], 1):
            w('**Touch %d**' % i)
            w('')
            if i == 1:
                w('Hi {{Greet}},  *(named campaign only)*')
                w('')
            for para in tokens(body).split('\n\n'):
                w(para)
                w('')
        w('Every touch then carries:')
        w('')
        w('> Best,')
        w('> {{sendingAccountFirstName}}')
        w('>')
        w('> Pye, 3552 Lorna Ridge Drive, Hoover AL 35216')
        w('>  ' + R.FOOTER.strip().split(chr(10))[-1])
        w('')
        w('---')
        w('')

    w('## Notes on what is deliberate')
    w('')
    w('- **The signature is a variable, not a name.** The nine mailboxes belong')
    w('  to three people, so two thirds of every send leaves from Littrell\'s or')
    w('  Rodrigo\'s address. Instantly fills in whoever actually sent it.')
    w('- **No links in touch 1.** The landing page and the booking link both sit')
    w('  in touch 3. A link in a first cold email from a domain registered on')
    w('  11 September is the most expensive thing we could add.')
    w('- **The scarcity line appears once**, at the end of touch 1. Repeating it')
    w('  on all four touches is what makes a sequence read as a blast.')
    w('- **Touch 2 answers what the catch is** on free hardware, in every')
    w('  sequence. Touch 1 does not, because the reader has not asked yet.')
    w('')
    w('## Still needed from Jegil')
    w('')
    w('1. Sign-off on the four sequences he has not seen. He approved the POS')
    w('   email; H is the biggest at %d leads and he has not read it.'
      % count['H - they run several locations'])
    w('2. Who answers replies, and how fast. They land in the US morning.')
    w('3. Is 30 Burgers on SkyTab? It changes nothing above, where the proof')
    w('   line names no POS, but it decides what we can say to the 11 SkyTab')
    w('   operators on the list.')
    w('4. Warranty, hardware upgrades, menu setup, ongoing support: are any')
    w('   included? Competitors charge $1,500-$5,000 upfront per kiosk and most')
    w('   require switching payment processor. If any of those are yes, they')
    w('   are the strongest thing we have after free hardware, and they belong')
    w('   in touch 2. None of it goes in until he confirms.')

    assert_resolved(o)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    io.open(a.out, 'w', encoding='utf-8', newline='\r\n').write('\n'.join(o) + '\n')
    print('%d lines -> %s' % (len(o), a.out))
    print('%d send-ready, %d greeted, %d no greeting'
          % (len(rows), n_named, len(rows) - n_named))


if __name__ == '__main__':
    main()
