"""The reply forwarder: Jegil gets an email whenever a prospect replies.

WHERE THIS RUNS
    On the Oracle box, not here. It needs the local n8n API on
    127.0.0.1:5678 and the `postgres` container to read n8n's own API key:

      scp -i "~/.claude/keys oracle/oracle_n8n_key.pem" \
          pipeline/reply_forwarder.py ubuntu@141.148.196.163:/tmp/
      ssh ... 'python3 /tmp/reply_forwarder.py <workflowId> <to> <minutes> [cc]'

    Live workflow id: drz27Gpzsd3j4Ybw  ("Pye - forward replies")

WHY IT POLLS INSTEAD OF TAKING A WEBHOOK
    Instantly can notify on reply, but only by POSTing to a URL: the webhook
    object has `target_hook_url` and no email field, and neither the campaign
    nor the mailbox object has any forwarding setting. So a relay is needed
    either way.

    That relay could have taken Instantly's `reply_received` webhook, and a
    Slack one already does. But this n8n is reachable only as
    http://vohru-n8n.duckdns.org:5678 with no TLS, so a webhook would carry
    the prospect's reply text across the internet in cleartext. Polling needs
    no inbound exposure at all, and it reads fields already verified against
    the live API rather than trusting an undocumented payload shape.

TWO FACTS IT DEPENDS ON, BOTH MEASURED RATHER THAN ASSUMED
    `ue_type == 2` is an inbound reply and `1` is one of our own sends. That
    was settled by checking it against whether the from-address is one of the
    nine mailboxes, not by reading it off the name.

    `GET /api/v2/emails` returns newest first. If it returned oldest first,
    the forwarder would stop seeing new replies the moment the unibox passed
    100 rows. At 100 rows a poll and at most 73 sends a day, a reply cannot
    fall out of reach between polls.

SENDING
    Via the `SMTP account` credential, which is smtp.gmail.com as
    ahmedarkham@gmail.com with an app password. The `Gmail account`
    OAuth2 credential on this n8n holds no token data and fails with
    "Unable to sign without access token"; re-authorising it needs an
    interactive Google login.

NEWSLETTER FILTER (live in the "New replies" code node, 2026-11-28)
    A lead's own Black Friday newsletter reached a mailbox and was forwarded
    to Jegil as a reply. The node now skips an inbound mail whose subject has
    no "Re:" AND whose body carries an unsubscribe or mailing-list marker
    (unsubscribe, kmail-lists, list-manage.com, mailchimp, klaviyo, manage
    preferences, view in browser). Skipped ids are marked seen. This script
    does not rewrite that node, so the filter survives a re-run.

DEDUPE, AND WHY THE ORDER OF NODES MATTERS
    Seen reply ids live in the workflow's static data. The node that records
    them sits AFTER the send, so a failed send marks nothing and the next
    poll retries it. That is not theoretical: the first run failed on the
    dead Gmail credential, recorded nothing, and the same reply went out
    intact once the send step was moved to SMTP.
"""
import json
import subprocess
import sys
import urllib.error
import urllib.request

BASE = 'http://127.0.0.1:5678/api/v1'
SMTP_CRED = ('xqoIGMYtfVvwehAq', 'SMTP account')
FROM = 'ahmedarkham@gmail.com'

if len(sys.argv) < 4:
    sys.exit(__doc__.strip().splitlines()[0] + '\n\n'
             '  python3 reply_forwarder.py <workflowId> <to> <minutes> [cc]')

WID, TO, MINUTES = sys.argv[1], sys.argv[2], int(sys.argv[3])
CC = sys.argv[4] if len(sys.argv) > 4 else ''


def n8n_key():
    sql = ('select "apiKey" from user_api_keys '
           'order by "createdAt" desc limit 1;')
    out = subprocess.run(
        ['sudo', 'docker', 'exec', 'postgres', 'psql', '-U', 'n8n', '-d',
         'n8n', '-t', '-A', '-c', sql],
        capture_output=True, text=True, check=True)
    lines = [x.strip() for x in out.stdout.splitlines() if x.strip()]
    if not lines:
        sys.exit('no n8n API key on record')
    return lines[0]


NK = n8n_key()


def call(method, path, body=None):
    req = urllib.request.Request(
        BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'X-N8N-API-KEY': NK, 'Content-Type': 'application/json',
                 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        sys.exit('n8n %s %s -> %s %s'
                 % (method, path, e.code, e.read().decode()[:400]))


TEXT = ('={{ $json.from }} replied to {{ $json.mailbox }}.\n\n'
        'Subject: {{ $json.subject }}\n'
        'When:    {{ $json.at }} UTC\n\n'
        '----- their reply -----\n'
        '{{ $json.text }}\n'
        '-----------------------\n\n'
        'Answer it in the Instantly unibox:\n'
        'https://app.instantly.ai/app/unibox\n')

wf = call('GET', '/workflows/%s' % WID)
nodes = []
for n in wf['nodes']:
    if n['name'] == 'Email the notification':
        n = {
            'id': 'n4', 'name': 'Email the notification',
            'type': 'n8n-nodes-base.emailSend', 'typeVersion': 2.1,
            'position': [660, 0],
            'parameters': {
                'fromEmail': FROM,
                'toEmail': TO,
                'subject': '=Pye reply from {{ $json.from }}',
                'emailFormat': 'text',
                'text': TEXT,
                'options': {'ccEmail': CC} if CC else {},
            },
            'credentials': {'smtp': {'id': SMTP_CRED[0],
                                     'name': SMTP_CRED[1]}},
        }
    elif n['name'] == 'Every few minutes':
        n['parameters'] = {'rule': {'interval': [
            {'field': 'minutes', 'minutesInterval': MINUTES}]}}
    nodes.append(n)

# an active workflow cannot be rewritten in place; put it back afterwards
call('POST', '/workflows/%s/deactivate' % WID)
call('PUT', '/workflows/%s' % WID, {
    'name': wf['name'],
    'nodes': nodes,
    'connections': wf['connections'],
    'settings': wf.get('settings') or {'executionOrder': 'v1'},
})
call('POST', '/workflows/%s/activate' % WID)
print('notifying : %s%s' % (TO, ('  cc ' + CC) if CC else ''))
print('polling   : every %d minute(s)' % MINUTES)
print('sending   : %s via %s' % (FROM, SMTP_CRED[1]))
