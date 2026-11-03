"""The single definition of which rows may be mailed.

This list used to live as a copy-pasted tuple in seven files: build_workbook,
export_instantly, preflight, write_status, hubspot_suppress and verify_emails.
Adding a reason meant editing all of them, and missing one meant a row the
pipeline believed was blocked would still be exported and sent. That is the
worst direction for this particular bug to fail in, so the list lives here now
and everything imports it.

A reason is a substring match against blocked_reason, which may hold several
reasons joined together.

  BLOCKED           why a row must never be mailed
  sendable(row)     True if this row can go out
"""

BLOCKED = (
    'one contact per business',   # a second address at a domain we already mail
    'outside ICP',                # fails Jegil's rule (POS vs location count)
    'dead domain',                # MX lookup found nowhere to deliver
    'failed verification',        # MillionVerifier: invalid, unknown, disposable
    'marked do not contact',      # a human typed it in the workbook
    'too old to claim',           # the franchise filing has aged out
    'already in HubSpot',         # Pye's own CRM already holds this person
    'not an operator',            # a franchisor or a catering contractor
    'held pending approval',      # segment parked until the client answers
    'asked us to contact someone else',   # they replied naming a colleague
    'held pending reputation',    # catch-all, waiting for sending history
    'suppressed',                 # opt-out or not an operator, data/suppress.csv
)


def sendable(row):
    """True when this row has a sequence, passes the ICP rule, and is unblocked.

    The copies this replaced did not agree. preflight and write_status tested
    `sequence`; export_instantly and verify_emails tested `icp_verdict`. They
    happened to select the same rows, but only by luck: a row with a sequence
    and no ICP verdict would have been counted by preflight and skipped by the
    export, and nothing would have reported the difference. Both conditions are
    required here.
    """
    if not row.get('sequence'):
        return False
    if not (row.get('icp_verdict') or '').startswith('pass'):
        return False
    reason = row.get('blocked_reason') or ''
    return not any(b in reason for b in BLOCKED)
