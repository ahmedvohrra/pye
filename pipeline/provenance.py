"""Where an email came from, recorded at the moment it is found.

CASL (Canada) and the Spam Act (Australia) both let us mail a business address
on implied consent only if we can later prove three things: the address was
conspicuously published, the page did not say it does not want unsolicited
email, and the message is relevant to the recipient's role. CASL s.13 puts the
burden of proof on the sender. Before this module the master held 60 columns
and none of them could answer "where did you get this address".

Four columns, the same names everywhere:

    email_source_url   the page (or record) the address was read from
    email_found_at     UTC date it was read, YYYY-MM-DD
    email_page_notice  none | found | unchecked | n/a | unknown
    email_context      how it was found, e.g. site:contact_page, osm_tag,
                       fdd_item20:signed_not_open, person_database:fullenrich

`none` means we read the page and it carried no no-unsolicited-email notice.
Only `none` on the business's own site supports implied consent. A person
database never does, because the business did not publish the address there.
Rows built before this module say `unknown` and must not be mailed abroad.

A source file that holds two addresses per row (data/raw *_pos.csv has `email`
and `rest_email`) keeps the second set under a prefix: rest_email_source_url
and so on. carry() maps either back to the master's names.
"""
import datetime
import re

COLUMNS = ['email_source_url', 'email_found_at', 'email_page_notice',
           'email_context']
UNKNOWN = 'unknown'

# The wording a business uses to refuse cold email. CASL s.10(9)(b) asks
# whether the publication "is accompanied by a statement" of exactly this, so
# the test is deliberately broad: a false "found" costs one lead, a false
# "none" is the violation.
NOTICE = re.compile(
    r'(no|not|don\'t|do not)\s+(wish\s+to\s+receive\s+)?(any\s+)?'
    r'((unsolicited|commercial|marketing|promotional|sales|bulk)\s+){1,3}'
    r'(e-?mails?|messages?|solicitations?|offers?)'
    r'|no\s+solicit(ing|ation|ations)?\b'
    r'|solicitors?\s+(will\s+be\s+)?(not\s+welcome|prohibited)'
    r'|not\s+(be\s+)?used\s+for\s+(marketing|solicitation)', re.I)


def notice_on(html):
    """'found' if the page says it does not want unsolicited email, else 'none'.
    Script and style blocks are stripped first, they are not what a reader sees."""
    if not html:
        return 'unchecked'
    text = re.sub(r'(?is)<(script|style|noscript)\b.*?</\1>', ' ', html)
    text = re.sub(r'<[^>]+>', ' ', text)
    return 'found' if NOTICE.search(text) else 'none'


def today():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')


def stamp(url, context, notice='unchecked', when=None, prefix=''):
    """The four columns for one address, ready to .update() into a row."""
    return {prefix + 'email_source_url': url or '',
            prefix + 'email_found_at': when or today(),
            prefix + 'email_page_notice': notice or 'unchecked',
            prefix + 'email_context': context or ''}


def blank(prefix=''):
    return {prefix + c: '' for c in COLUMNS}


def carry(row, prefix=''):
    """Read a source row's provenance back under the master's column names.
    Empty values stay empty, so the master's 'never overwrite' rule still holds."""
    return {c: (row.get(prefix + c) or '') for c in COLUMNS}


def fill_unknown(row):
    """For rows whose address predates provenance. Honest, not optimistic."""
    for c in COLUMNS:
        if not row.get(c):
            row[c] = UNKNOWN
    return row


def header_for(path, fields, prefix=''):
    """Columns for a file opened in append mode. An existing file keeps its own
    header, or the new rows would land under the wrong column names; only a new
    file gets the provenance columns. Rows appended to an old file therefore
    carry none and reach the master as 'unknown', which is the truth."""
    import csv
    import os
    if os.path.exists(path):
        with open(path, encoding='utf-8-sig', newline='') as f:
            head = next(csv.reader(f), None)
        if head:
            return head
    return list(fields) + [prefix + c for c in COLUMNS
                           if prefix + c not in fields]


def osm_url(kind, ident):
    return 'https://www.openstreetmap.org/{}/{}'.format(kind, ident) if ident else ''
