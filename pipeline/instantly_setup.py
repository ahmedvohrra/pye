"""Create the Pye campaigns in Instantly, paused, from build/instantly/*_template.txt.

Nothing is activated and no leads are uploaded here. Leads go in only after
MillionVerifier has run; a campaign with unverified leads is one click away
from burning the domain.

Settings, and why:
  schedule      Tue-Thu 10:00-11:30, America/Detroit (Eastern). Instantly only
                accepts its own timezone list: America/New_York and US/Eastern
                are rejected, America/Detroit and America/Chicago work.
  daily_limit   20, which is what the single warming mailbox allows today.
  open/link tracking off   a tracking pixel and rewritten links cost inbox
                placement, and the only link we send is in step 3.
  stop_on_reply / stop_for_company   one reply ends the sequence for that
                company, not just that person.
  text_only     plain text lands better and matches how the copy reads.

Steps 2-4 carry an empty subject, so Instantly sends them as replies in the
same thread. Delays: 3, 4 then 7 days.

  python instantly_setup.py --dry-run      # show what would be created
  python instantly_setup.py                # create them, paused
"""
import glob, os, re, sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from instantly_api import api, paged

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TEMPLATES = os.path.join(ROOT, 'build', 'instantly')
# Only used to compute each campaign's own daily_limit, and it never binds.
# Checked against the API on 2026-10-12: every one of the nine mailboxes is
# set to 30 a day in Instantly, not 20, so real throughput is 270 a day across
# all campaigns and the 180 computed here is never the limit that stops a send.
# Left at 20 deliberately: raising it would raise what the campaigns are
# allowed to send, which is Jegil's call and not a tidy-up.
MAILBOX_LIMIT = 20
TIMEZONE = 'America/Detroit'
# GAPS are the waits BETWEEN the four emails: touch 2 three days after touch
# 1, touch 3 four days after touch 2, touch 4 seven days after touch 3. Four
# emails have three gaps, and Instantly's editor shows exactly three
# "Wait N Days" controls, sitting after emails 1, 2 and 3 with none after
# email 4. That was read off a live campaign in the UI on 2026-10-14 rather
# than inferred from the API.
GAPS = [3, 4, 7]

# The API does store a `delay` on every step though, the last one included,
# where it has no control in the editor and nothing after it to schedule.
# TRAILING fills that slot. It is deliberately not 0: Instantly documents 0
# as "sends the next step immediately", nothing official exempts the final
# step, and subsequences would make "the next step" mean something real. A
# positive value costs nothing and cannot misfire.
#
# A step's delay is the wait AFTER it, never before it. This list was
# [0, 3, 4, 7] until 2026-10-13, written as though it meant "touch 1 on day
# 0, touch 2 on day 3". Step 1 therefore said "wait zero days", and on the
# first live night 65 of 73 leads got touch 1 and touch 2 about ten minutes
# apart, the second arriving as "Re:" the first.
TRAILING = 7

DELAYS = GAPS + [TRAILING]


def parse_template(path):
    text = open(path, encoding='utf-8').read()
    subject = re.search(r'^SUBJECT: (.+)$', text, re.M).group(1).strip()
    steps = re.split(r'^----- STEP \d+ -----$', text, flags=re.M)[1:]
    return subject, [s.strip() for s in steps]


def to_html(body):
    """Instantly stores HTML. Our copy is plain text with blank-line paragraphs.

    Every line goes inside its own <div>. Instantly's editor sanitises what the
    API sends and DROPS bare text nodes: a body built as "Hi there<br><br>You're
    running Toast" came back from the API as nothing but twelve <br /> tags, the
    line breaks kept and every word gone. The campaigns looked correct in the
    list view and would have sent empty emails.

    Found 2026-10-09 by reading a created campaign back through the API. The
    create call returned 200 and the editor showed a blank body, so nothing
    before that point complained.
    """
    out = []
    for para in [p for p in body.split('\n\n')]:
        if not para.strip():
            continue
        if out:
            out.append('<div><br /></div>')          # the blank line between
        for line in para.split('\n'):
            out.append('<div>%s</div>' % (escape(line) if line.strip() else '<br />'))
    return ''.join(out)


def campaign_body(name, subject, steps, mailboxes):
    return {
        'name': name,
        'campaign_schedule': {'schedules': [{
            'name': 'Tue-Thu mornings',
            # 10:00-11:30 Eastern, chosen 2026-10-13. The list spans four
            # timezones and Instantly sends everyone on one clock, so 08:00
            # Eastern was 05:00 for the 338 Pacific operators. This window is
            # 07:00-08:30 Pacific through 10:00-11:30 Eastern: nobody before
            # 7am local, and nobody inside a lunch rush, which starts 11:30.
            'timing': {'from': '10:00', 'to': '11:30'},
            # Monday added 2026-10-19. It is the restaurant trade's slowest
            # day, which is exactly when an operator reads email, and it
            # takes the week from three send days to four. Friday stays off:
            # weekend deliveries and prep land then.
            #
            # The nine live campaigns were patched separately, and this line
            # was missed, so the SpotOn campaign created the next day was
            # born on Tue-Thu and had to be fixed by hand. Changing it here
            # is what stops the next new campaign repeating that.
            'days': {'0': False, '1': True, '2': True, '3': True, '4': True,
                     '5': False, '6': False},
            'timezone': TIMEZONE}]},
        'sequences': [{'steps': [
            {'type': 'email', 'delay': DELAYS[i] if i < len(DELAYS) else 7,
             'variants': [{'subject': subject if i == 0 else '',
                           'body': to_html(step)}]}
            for i, step in enumerate(steps)]}],
        'email_list': mailboxes,
        'daily_limit': MAILBOX_LIMIT * max(1, len(mailboxes)),
        'stop_on_reply': True,
        'stop_for_company': True,
        'link_tracking': False,
        'open_tracking': False,
        'text_only': True,
    }


def main():
    dry = '--dry-run' in sys.argv
    accounts = paged('/api/v2/accounts')
    if not isinstance(accounts, list):
        sys.exit('could not read accounts: %s' % accounts)
    mailboxes = [a['email'] for a in accounts]
    print('%d mailbox(es): %s' % (len(mailboxes), ', '.join(mailboxes)))

    existing = paged('/api/v2/campaigns')
    existing = existing if isinstance(existing, list) else []
    by_name = {c.get('name'): c for c in existing}

    for c in existing:
        # Every scratch campaign is named 'ZZ ...', but this matched only
        # 'ZZ probe', so 'ZZ end-to-end test' survived every rebuild and sat
        # active for nine days, sending seven days a week from the production
        # mailboxes. The prefix is the convention; match the convention.
        if str(c.get('name', '')).startswith('ZZ '):
            print('deleting scratch campaign %s' % c['name'])
            if not dry:
                api('DELETE', '/api/v2/campaigns/%s' % c['id'])

    made = 0
    for path in sorted(glob.glob(os.path.join(TEMPLATES, '*_template.txt'))):
        short = os.path.basename(path).replace('_template.txt', '')
        name = 'Pye ' + short.replace('_', ' ')
        subject, steps = parse_template(path)
        if name in by_name:
            # Re-push the sequence rather than skip. A campaign can exist with
            # the right shape and an empty body (see to_html), so "it is already
            # there" is not the same as "it is correct".
            if dry:
                print('%-36s exists, would re-push %d steps' % (name, len(steps)))
                continue
            cid = by_name[name]['id']
            r = api('PATCH', '/api/v2/campaigns/%s' % cid,
                    {'sequences': campaign_body(name, subject, steps,
                                                mailboxes)['sequences']})
            check = api('GET', '/api/v2/campaigns/%s' % cid)
            n = len((((check.get('sequences') or [{}])[0].get('steps') or [{}])[0]
                     .get('variants') or [{}])[0].get('body') or '')
            print('%-36s re-pushed, step 1 body now %d chars' % (name, n))
            continue
        print('%-36s %d steps, subject %r' % (name, len(steps), subject))
        if dry:
            continue
        r = api('POST', '/api/v2/campaigns', campaign_body(name, subject, steps, mailboxes))
        if '_error' in r:
            print('   FAILED: %s' % str(r['_error'])[:160])
        else:
            made += 1
            print('   created %s (status %s, paused)' % (r.get('id'), r.get('status')))
    print('\n%d campaigns created. None activated, no leads uploaded.' % made)


if __name__ == '__main__':
    main()
