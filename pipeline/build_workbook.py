"""Build the one workbook: every contact, what we know, the copy they get, and
the three columns a human is allowed to change.

Upload the output to Drive and it opens as a Google Sheet with all tabs intact.

THE RULE, and the one exception to it.

Everything here is a VIEW. Enrichment happens in the pipeline, master.csv is
rebuilt, this file is thrown away and regenerated. One direction only, because
two editable copies of the same list means nobody knows which is right.

The exception is three amber columns at the left of the row tabs --
note_status, note_owner, note. Those are yours. read_notes.py lifts them out
before a rebuild overwrites the file and build_master merges them back on, so
they are the one thing here that survives. See pipeline/notes.py.

Nothing else you type is saved. Change a signal by fixing the pipeline.

  python build_workbook.py ../master_with_copy.csv -o ../Pye-master.xlsx
"""
import argparse
import csv
import collections
import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from sendable import sendable
import notes as N

HEAD = PatternFill('solid', fgColor='1F2937')
HEADFONT = Font(color='FFFFFF', bold=True, size=10)
# the human-owned columns get their own colour, so "which of these can I
# change" is answered by looking rather than by asking.
MINE = PatternFill('solid', fgColor='B45309')
MINEFILL = PatternFill('solid', fgColor='FEF3C7')
TITLE = Font(bold=True, size=14)
MUTED = Font(color='6B7280', size=10)
OK = Font(color='166534', bold=True)
THIN = Border(*[Side(style='thin', color='D1D5DB')] * 4)

COLUMN_NOTES = [
    ('note_status', 'YOURS TO EDIT. Pick from the dropdown. "do not contact" is '
                    'not just a label: the next rebuild blocks that row and it '
                    'stops being exported to Instantly.'),
    ('note_owner', 'YOURS TO EDIT. Who is handling this contact.'),
    ('note', 'YOURS TO EDIT. Free text. What was said, what to do next, why this '
             'row is odd. This is the only column in the file where a human '
             'judgement is allowed to live.'),
    ('email', 'The address we mail. One row per address, deduped across all four sources.'),
    ('email_type', 'person or role. A role inbox (info@, catering@) never gets greeted by name.'),
    ('first_name', 'Blank on most rows. Most cities publish no owner name; NYC publishes none.'),
    ('title', 'Mostly Littrell rows, which came with job titles attached.'),
    ('restaurant', 'The trading name, used in the copy. On franchise rows this is the '
                   'brand, cleaned up: the filings write it as HARDEE’S (AA).'),
    ('source', 'our_scrape, osm_discovery, littrell or fdd. The SOURCES tab explains each.'),
    ('units_site', 'The SAME count, re-read from their own site by a different '
                   'method (store pages in their sitemap, schema.org addresses, '
                   'distinct ZIPs or street addresses). Blank means the site '
                   'did not expose a countable list, NOT that the row is wrong: '
                   'every low read came back as exactly 2, which is the '
                   'method\'s floor. 210 of 423 sites could be counted and 181 '
                   'of those confirmed 3 or more.'),
    ('units_site_method', 'Which of the four methods answered. sitemap is the '
                          'strongest, address the weakest.'),
    ('name_source', 'Blank means the name came with the source data. '
                    '"their site" means name_scan.py read it off their About '
                    'or Team page, and name_evidence holds the sentence.'),
    ('phone', 'The number on their own website. A business line, not an owner '
              'mobile: on a chain it is usually head office, on a single site '
              'it is the dining room. We do not hold mobiles and did not buy any.'),
    ('phone_source', 'Blank means it came with the source row. "their site" means '
                     'phone_scan.py read it: tel = a click-to-call link, '
                     'text = printed on the page.'),
    ('phone_all', 'Every number that site published. On a multi-unit operator '
                  'this IS the location list, so it is a second way to check '
                  'units_seen without taking our word for it.'),
    ('pos_vendor', 'Their ordering vendor, read off their own website. Drives sequences E and E2.'),
    ('pos_confidence', 'high = the vendor runs the POS. low = an ordering layer, so '
                       'we do not claim to know their POS.'),
    ('pos_evidence', 'The exact string matched on their page. Check this before trusting the vendor.'),
    ('units_seen', 'How many of their locations we found, counted from their own '
                   'website. A FLOOR, never a census: we covered 11 metros, so an '
                   'operator spread wider reads low. It also cannot spot a national '
                   'chain with one outlet here.'),
    ('units_evidence', 'The pages the location count was read from. This is what makes '
                       'the count checkable instead of a number to trust.'),
    ('icp_verdict', 'Why this row passes Jègil’s rule: a location count, a '
                    'Shift4 or SpotOn POS at a single site, or a franchisee opening a '
                    'store. Every send-ready row has one.'),
    ('icp_band', 'units_seen bucketed. Blank on franchise rows, which qualify by '
                 'the filing rather than by a location count.'),
    ('country_flag', 'Set only when a row is not confirmed US. Foreign rows have had '
                     'their sequence cleared.'),
    ('review_category', 'Which complaint their reviews support. Blank on every row '
                        'today: the review scan has not been run.'),
    ('job_signal', 'Only set when a dated posting matched their name AND city AND a '
                   'counter role. Blank on every row today.'),
    ('signal', 'The specific fact the email asserts. If this is blank we have nothing '
               'true to say, so there is no email.'),
    ('sequence', 'Which sequence they get. Blank = no trigger found, so not mailable.'),
    ('copy_variant', 'named or no-name. Decided by whether a real first name exists '
                     'and it is not a role inbox.'),
    ('touch1_subject', 'The subject line, rendered for this row.'),
    ('touch1_body', 'The actual first email this person receives. Read a few before any send.'),
    ('mx_status', 'Whether the domain has anywhere to deliver mail. Checked on every row.'),
    ('verified_status', 'MillionVerifier. ok and catch_all send. invalid and unknown '
                        'are blocked. catch_all means the domain accepts everything, '
                        'which is how most restaurants on Google Workspace look, so '
                        'treating it as bad would throw away a third of the list.'),
    ('merge_field_problem', 'Any placeholder that failed to fill. Must be empty before sending.'),
    ('business_dupe', 'On a held-back row, who won the slot at that business.'),
    ('mailable', 'yes only when there is an email, a signal, a sequence, an ICP pass '
                 'and a verification verdict that is not a refusal.'),
    ('blocked_reason', 'Plain-English reason this row cannot be sent. Sort ALL '
                       'CONTACTS by this and you have the work queue.'),
]

TOOLS = [
    ('Instantly', '$97/mo', 'Live',
     'The sending engine.',
     'Warms the nine mailboxes, paces sending so it looks human, runs the four-touch '
     'sequences, and gives one unified inbox to answer replies from. Upgraded from '
     'the $47 tier because that one caps how many mailboxes can be connected.'),
    ('Domains + mailboxes', '$144/yr', 'Live',
     'Three sending domains, nine mailboxes.',
     'getpye.com, trypye.com, pyekiosks.com. We never send from mypyepos.com, so if '
     'a sending domain burns, the client’s real domain is untouched.'),
    ('MillionVerifier', '$89 once', 'Done',
     'Checks an address is real before we mail it.',
     '1,672 addresses checked, 218 refused and removed. A live domain is not a live '
     'mailbox, and bounces hurt most during warmup, when a new domain has no '
     'reputation to spend. About 8,400 credits left, enough for everything ahead.'),
    ('Apify', '$19/mo', 'Paid, not yet used',
     'Reads Google reviews and job postings.',
     'On Jègil’s account. Unlocks sequences A, B and C, which are written but '
     'cannot be sent because we will not claim a trigger we have not checked. About '
     '$3 of usage would cover a first review sample.'),
    ('HubSpot (read-only)', 'free', 'Running',
     'Checks our list against people Pye already knows.',
     'Their CRM goes back to 2021. A cold email landing on an existing customer or a '
     'live deal is not a bounce you can recover from. The key carries read access to '
     'contacts and companies and nothing else, so this cannot alter their CRM.'),
    ('FullEnrich', '~$49/1k', 'Rejected',
     'Finds email addresses for contacts we only have names for.',
     'Tested and rejected for franchise operators: 0 of 8, and some results looked '
     'verified but resolved to the franchisor’s head office rather than the '
     'operator. Works on independents (60%, n=15) but we do not need it to launch.'),
]


def sources_table(rows):
    """Built from the data, not typed. The hardcoded 3,252 was already stale."""
    n = collections.Counter(r.get('source') for r in rows)
    ready = collections.Counter(r.get('source') for r in rows if sendable(r))

    def pair(k):
        return '{:,} of {:,}'.format(ready.get(k, 0), n.get(k, 0))

    return [
        ('our_scrape', pair('our_scrape'),
         'OpenStreetMap venues in 11 metros, plus city licence data, plus each '
         'restaurant’s own website',
         'Free, and the only source where we control the method end to end. About a '
         'third of venues publish an email we can find. The ordering-vendor column '
         'was re-read from scratch on 2026-09-12 after the old patterns were found '
         'to match visible text rather than links; every detection now carries the '
         'exact string it matched, in pos_evidence.'),
        ('osm_discovery', pair('osm_discovery'),
         'The nationwide OpenStreetMap file, grouped by shared website',
         'Built to answer the hardest part of Jègil’s rule. A website used by '
         '3 to 15 distinct stores is a multi-location operator by construction, so '
         'these rows qualify on evidence rather than on an estimate. National chains '
         'are excluded on purpose: head office buys the kiosks, not the operator.'),
        ('littrell', pair('littrell'),
         'Brizo data, reviewed by the second contractor Jègil already pays',
         'Zero overlap with our list, so it is pure addition, and its strength is '
         'exactly what ours lacks: real names and job titles. 56% of the raw file '
         'was last seen in 2023 and 8% was not a restaurant (Anheuser-Busch, '
         'breweries, airline catering); both filtered out before import.'),
        ('fdd', pair('fdd'),
         'Franchise Disclosure Documents, Item 20, read state by state',
         'Someone named in a filing as signed-but-not-yet-open is the cleanest '
         'trigger on the list: they are buying equipment right now and the date is '
         'in a public document. Also the dirtiest source, at 19.5% invalid against '
         '4.5% for our own scrape, because filing addresses go stale. 12 brands were '
         'hand-removed for not being restaurants at all.'),
    ]


SEQ_NOTES = [
    ('H - they run several locations',
     'We can count 3+ of their locations from their own website, but their POS is '
     'not visible',
     'LIVE'),
    ('D - opening a location',
     'Named in a franchise filing as signed but not yet open',
     'LIVE'),
    ('E - we can see their POS',
     'Their ordering vendor is readable on their own website. Leads on the cash gap',
     'LIVE'),
    ('G - they pay for their own ordering',
     'They pay monthly for ChowNow, BentoBox or Popmenu',
     'LIVE'),
    ('F - they use a delivery marketplace',
     'They take orders through DoorDash, UberEats, Grubhub or Slice',
     'LIVE'),
    ('A - hiring counter staff',
     'A dated job posting matching their name and their city',
     'Written, NOT live - needs the Apify scan'),
    ('B - reviews mention the wait',
     'Wait complaints in their 3-star-and-below reviews',
     'Written, NOT live - needs the Apify scan'),
    ('C - reviews mention order accuracy',
     'Wrong-order complaints in their 3-star-and-below reviews',
     'Written, NOT live - needs the Apify scan'),
]


def style_header(ws, cols, row=1, mine=()):
    for c, name in enumerate(cols, 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = MINE if name in mine else HEAD
        cell.font = HEADFONT
        cell.alignment = Alignment(vertical='center', wrap_text=True)
    # freeze past the editable block, so the amber columns stay on screen while
    # you scroll right to read the copy.
    #
    # By reference, not by ws.cell(). Asking openpyxl for a cell creates it and
    # moves the append cursor past it, which is why every row tab in this
    # workbook used to carry one blank row between the header and the data.
    ws.freeze_panes = '%s%d' % (get_column_letter(len(mine) + 1), row + 1)


def widths(ws, spec):
    for i, w in enumerate(spec, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def sheet_readme(wb, rows, ready):
    ws = wb.create_sheet('READ ME FIRST')
    seq = collections.Counter(r['sequence'] for r in ready)
    src = collections.Counter(r['source'] for r in ready)
    ver = collections.Counter(r.get('verified_status') for r in rows)
    lines = [
        ('Pye outbound — the one workbook', TITLE),
        ('Regenerated {}. Every number on this tab is counted from the data, '
         'never typed.'.format(datetime.date.today().strftime('%d %B %Y')), MUTED),
        ('', None),
        ('Every contact we hold, what we know about each one, and the exact email '
         'they receive.', None),
        ('', None),
        ('WHAT YOU MAY EDIT', Font(bold=True)),
        ('Three columns, amber headers, at the far left of SEND READY, HELD BACK '
         'and ALL CONTACTS:', None),
        ('      note_status      pick from the dropdown', None),
        ('      note_owner       who is handling it', None),
        ('      note             free text', None),
        ('Those survive a rebuild. Everything else in this file is regenerated, and '
         'anything you type into it is lost.', MUTED),
        ('Marking a row "do not contact" genuinely stops the send: it becomes a '
         'blocked reason on the next rebuild and the row drops out of the Instantly '
         'export.', MUTED),
        ('To change a signal, a name or a sequence, fix it in the pipeline. Not here.', MUTED),
        ('', None),
        ('WHERE THINGS STAND', Font(bold=True)),
        ('Total contacts held: {:,}'.format(len(rows)), None),
        ('Send-ready, one contact per business: {:,}'.format(len(ready)), OK),
        ('Verified: {:,} confirmed, {:,} catch-all (still sendable), {:,} refused '
         'and removed'.format(ver.get('ok', 0), ver.get('catch_all', 0),
                              ver.get('invalid', 0) + ver.get('unknown', 0)), None),
        ('No signal yet, so nothing true to say: {:,}'.format(
            sum(1 for r in rows if not r.get('sequence'))), None),
        ('', None),
        ('Send-ready by sequence:', Font(bold=True)),
    ] + [('      {:<44s}{:>6,}'.format(k, v), None) for k, v in seq.most_common()] + [
        ('', None),
        ('Send-ready by source:', Font(bold=True)),
    ] + [('      {:<44s}{:>6,}'.format(k, v), None) for k, v in src.most_common()] + [
        ('', None),
        ('WHAT IS STILL OPEN', Font(bold=True)),
        ('Warmup is running on all nine mailboxes and finishes around 14 October. '
         'Nothing sends before then.', None),
        ('Sequences A, B and C are written but cannot be sent until the review and '
         'job scans have run. We do not claim a trigger we have not checked.', None),
        ('Reply handling, a booking link and what counts as a qualified meeting are '
         'Jègil’s to decide.', None),
        ('', None),
        ('A blank cell is not missing data. It is a to-do.', MUTED),
        ('Sort ALL CONTACTS by blocked_reason and you have the work queue.', MUTED),
        ('', None),
        ('THE TABS', Font(bold=True)),
        ('SEND READY        the rows that can be mailed, with their copy attached', None),
        ('HELD BACK         a colleague at the same business is already being contacted', None),
        ('ALL CONTACTS      everything, including rows still missing a signal', None),
        ('MY NOTES          only the rows somebody has written on', None),
        ('SEQUENCES         every sequence, what it claims, and whether it is live', None),
        ('COLUMN GUIDE      what every column means', None),
        ('TOOLS             what each tool is for, what it costs, where it stands', None),
        ('SOURCES           where each list came from and how much to trust it', None),
    ]
    for i, (text, font) in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=text)
        if font:
            c.font = font
    widths(ws, [112])
    return ws


def sheet_rows(wb, name, rows, cols, note=None):
    """A row tab. The three editable columns are forced to the front."""
    cols = N.FIELDS + [c for c in cols if c not in N.FIELDS]
    ws = wb.create_sheet(name)
    start = 1
    if note:
        ws.cell(row=1, column=1, value=note).font = MUTED
        start = 3
    for j, c in enumerate(cols, 1):
        ws.cell(row=start, column=j, value=c)
    style_header(ws, cols, row=start, mine=set(N.FIELDS))
    for r in rows:
        ws.append([r.get(c, '') for c in cols])
    wide = {'touch1_body': 70, 'touch2_body': 70, 'touch3_body': 70,
            'touch4_body': 60, 'review_evidence': 50, 'touch1_subject': 26,
            'email': 32, 'restaurant': 26, 'blocked_reason': 24, 'signal': 28,
            'sequence': 34, 'website': 30, 'address': 30, 'title': 22,
            'icp_verdict': 26, 'units_evidence': 34, 'pos_evidence': 30,
            'note': 44, 'note_status': 18, 'note_owner': 14}
    widths(ws, [wide.get(c, 14) for c in cols])
    for row in ws.iter_rows(min_row=start + 1):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical='top')

    # tint the editable columns down the whole tab, so the boundary between
    # "generated" and "mine" is visible while scrolling, not only at the header
    last = max(ws.max_row, start + 1)
    for j in range(1, len(N.FIELDS) + 1):
        for i in range(start + 1, last + 1):
            ws.cell(row=i, column=j).fill = MINEFILL

    # the dropdown. A free-text status column turns into "replied", "Replied",
    # "reply recd" within a week and stops being countable.
    dv = DataValidation(type='list',
                        formula1='"%s"' % ','.join(s for s in N.STATUS if s),
                        allow_blank=True, showDropDown=False)
    dv.errorTitle = 'Not a status'
    dv.error = 'Pick one from the list, or leave it blank.'
    ws.add_data_validation(dv)
    dv.add('A{}:A{}'.format(start + 1, last))

    ws.auto_filter.ref = '{}{}:{}{}'.format(
        'A', start, get_column_letter(len(cols)), ws.max_row)
    return ws


def sheet_table(wb, name, headers, data, colwidths, title=None):
    ws = wb.create_sheet(name)
    start = 1
    if title:
        ws.cell(row=1, column=1, value=title).font = TITLE
        start = 3
    for j, h in enumerate(headers, 1):
        ws.cell(row=start, column=j, value=h)
    style_header(ws, headers, row=start)
    for d in data:
        ws.append(list(d))
    widths(ws, colwidths)
    for row in ws.iter_rows(min_row=start, max_row=ws.max_row,
                            max_col=len(headers)):
        for cell in row:
            cell.border = THIN
            if cell.row > start:
                cell.alignment = Alignment(wrap_text=True, vertical='top')
    return ws


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='Pye-master.xlsx')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    ready = [r for r in rows if sendable(r)]
    held = [r for r in rows if 'one contact per business'
            in (r.get('blocked_reason') or '')]
    written = [r for r in rows if any(r.get(f) for f in N.FIELDS)]

    # Grouped left to right the way a row is read: who, the business, why they
    # qualify (with the evidence), the copy, then status.
    send_cols = ['email', 'first_name', 'last_name', 'title',
                 'restaurant', 'website', 'phone', 'phone_all', 'city', 'state',
                 'sequence', 'signal', 'pos_vendor', 'units_seen', 'units_site',
                 'units_evidence', 'icp_verdict',
                 'review_category', 'review_evidence', 'job_signal',
                 'copy_variant', 'touch1_subject',
                 'touch1_body', 'touch2_body', 'touch3_body', 'touch4_body',
                 'mx_status', 'verified_status', 'source',
                 'merge_field_problem', 'business_dupe', 'blocked_reason']
    all_cols = list(rows[0].keys())

    wb = Workbook()
    wb.remove(wb.active)
    sheet_readme(wb, rows, ready)
    sheet_rows(wb, 'SEND READY', ready, send_cols,
               note='{:,} rows with a proven trigger that passed verification. Read a '
                    'few touch1_body cells before any send — that is the actual '
                    'email that goes out. The three amber columns on the left are '
                    'yours to edit; everything else is regenerated.'.format(len(ready)))
    sheet_rows(wb, 'HELD BACK', held, send_cols,
               note='{:,} contacts at a business where somebody else is already being '
                    'contacted. Not deleted — business_dupe names who won the slot, '
                    'so if that address bounces there is a documented second choice '
                    'rather than a guess. Mailing several people at one company in the '
                    'same week is a spam pattern, not extra reach.'.format(len(held)))
    sheet_rows(wb, 'ALL CONTACTS', rows, all_cols,
               note='Everything we hold, all four sources. Sort by blocked_reason to '
                    'see what each row still needs.')
    sheet_rows(wb, 'MY NOTES', written, send_cols,
               note='{:,} rows somebody has written on. A filtered view of the same '
                    'three columns, so editing here or on SEND READY is the same '
                    'thing. Empty until someone writes something.'.format(len(written)))
    sheet_table(wb, 'SEQUENCES', ['Sequence', 'What has to be true about this row',
                                  'Status'],
                SEQ_NOTES, [38, 62, 30],
                title='A sequence is only sent where its trigger is proven on that row.')
    sheet_table(wb, 'COLUMN GUIDE', ['Column', 'What it means'],
                COLUMN_NOTES, [24, 100],
                title='What every column means')
    sheet_table(wb, 'TOOLS', ['Tool', 'Cost', 'Status', 'What it is', 'Why we need it'],
                TOOLS, [20, 12, 20, 40, 72],
                title='The stack, and what each piece is for')
    sheet_table(wb, 'SOURCES', ['Source', 'Send-ready', 'How it was built',
                                'How much to trust it'],
                sources_table(rows), [16, 18, 52, 78],
                title='Where the contacts came from')
    wb.save(a.out)

    print('{:,} rows, {:,} send-ready, {:,} with notes -> {}'.format(
        len(rows), len(ready), len(written), a.out))
    print('tabs: ' + ', '.join(wb.sheetnames))


if __name__ == '__main__':
    main()
