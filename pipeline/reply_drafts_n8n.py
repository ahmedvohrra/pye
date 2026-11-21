"""Add a reply draft for Ahmed to the live reply forwarder (n8n).

The forwarder ("Pye - forward replies", drz27Gpzsd3j4Ybw, see
reply_forwarder.py) polls Instantly every 5 minutes and emails Jegil, Ahmed
cc'd, on every new reply. This adds a second branch:

  New replies -> Draft a reply (code) -> Email the draft to Ahmed

The draft is picked from docs/drafts/reply-templates.md by keywords, the
same rule order as replies_digest.py. Free: no LLM, no paid API. It goes only
to ahmedarkham@gmail.com, never to the lead and never to Jegil. Jegil's own
notification is not changed. Sending to a lead still needs Ahmed's yes and
send_followups.py.

Runs ON the Oracle box (needs the local n8n API and the postgres container):
  scp -i "~/.claude/keys oracle/oracle_n8n_key.pem" pipeline/reply_drafts_n8n.py ubuntu@141.148.196.163:/tmp/
  ssh ... 'python3 /tmp/reply_drafts_n8n.py'
Re-running replaces the two nodes; it does not add duplicates.
"""
import json
import subprocess
import sys
import urllib.error
import urllib.request

BASE = 'http://127.0.0.1:5678/api/v1'
WID = 'drz27Gpzsd3j4Ybw'
SMTP_CRED = {'id': 'xqoIGMYtfVvwehAq', 'name': 'SMTP account'}
AHMED = 'ahmedarkham@gmail.com'

DRAFT_JS = r"""
// Pick a draft from Ahmed's reply templates (docs/drafts/reply-templates.md).
// Keyword rules, first match wins, same order as replies_digest.py.
const SENDER = {jegil: 'Jegil', littrell: 'Littrell', rodrigo: 'Rodrigo'};
const RULES = [
  ['bounce', /undeliverable|delivery (status|has failed)|mailer-daemon|address not found|could not be delivered/i],
  ['unsubscribe', /^\W*(stop|unsubscribe|remove)\b|remove (me|us)|take (me|us) off|do not (contact|email)|unsubscribe/i],
  ['auto reply', /out of (the )?office|auto(matic)? ?reply|not regularly monitored|thank you for (emailing|contacting|reaching)|will respond within|we have received your/i],
  ['not now', /not (right )?now|no immediate need|maybe later|next year|reach out (again )?in|not at this time|in the future/i],
  ['referral', /reach out to|contact (my|our)|talk to|speak (to|with)|forward(ed)? (this|you)|not the (right|owner|person)|you('ll| will) want/i],
  ['no', /\b(not interested|no thanks|no thank you|we('re| are) (all )?set|already have|pass\b)/i],
  ['price', /how much|price|pricing|cost|fee|monthly|rates?\b|quote/i],
  ['pos', /\b(pos|toast|square|clover|spoton|skytab|shift4|hungerrush|aloha|revel|lightspeed)\b|work with (our|my)|integrat/i],
  ['info', /more info|send (me|us|over)|details|brochure|information|learn more/i],
  ['interested', /interested|sounds good|let'?s talk|tell me more|yes\b|sure\b|call me|set up|schedule/i],
];
function draft(kind, first, who) {
  const hi = 'Hi ' + first + ',\n\n';
  const end = '\n\nBest,\n' + who;
  const T = '[two times from Jegil\'s calendar, their time zone]';
  switch (kind) {
    case 'interested': return hi + 'Great to hear. Would ' + T + ' work for a 10-minute call? I\'ll show you how Pye works with [their POS] and what it would cost for [business].\n\nIf neither time works, send me one that does.' + end;
    case 'price': return hi + 'Here are the numbers:\n\n- [plan 1]\n- [plan 2]\n- [plan 3]\n\nThat covers the kiosk and the software. You keep [their POS] and your card processing stays as it is.\n\nWant me to hold ' + T + ' for a 10-minute walkthrough?' + end + '\n\n(Price sheet still waits on Jegil. Do not send prices until he confirms.)';
    case 'pos': return hi + 'Yes, Pye works with [their POS]. Orders go straight into [their POS] like any other ticket, so your menu and reports stay the same.\n\nWould ' + T + ' work for a quick look?' + end + '\n\n(Only if that POS is on Jegil\'s supported list.)';
    case 'info': return hi + 'Sure. Here\'s what it looks like, with photos: https://lp.mypyepos.com/quick-service-restaurant/\n\nIn short: guests order and pay at the kiosk, card or cash, and the order goes straight into [their POS]. No upfront hardware cost.\n\nHappy to answer anything here, or walk you through it on ' + T + '.' + end;
    case 'not now': return 'Thanks' + (first === 'there' ? '' : ' ' + first) + ', appreciate you letting me know.\n\nQuick question so I check back at the right time: is it the timing or the budget?' + end;
    case 'referral': return 'Thanks' + (first === 'there' ? '' : ' ' + first) + ', that helps. I\'ll reach out to [name] directly.' + end + '\n\n(Add the new address to data/referrals.csv. Do not email the referral from here.)';
    case 'question': return hi + '[Answer their question in one or two lines.]\n\nWould ' + T + ' work for a 10-minute call?' + end;
    default: return '';
  }
}
const out = [];
for (const it of $input.all()) {
  const j = it.json;
  // only their own words, not the quoted thread under them
  const own = (j.text || '').split(/\n\s*On .{5,80}wrote:|\n-{2,}\s*Original Message|\nFrom: /)[0].trim();
  let kind = 'question';
  for (const [k, re] of RULES) { if (re.test(own)) { kind = k; break; } }
  const box = (j.mailbox || '').toLowerCase().split('@')[0];
  const who = SENDER[box] || 'Jegil';
  // a first name only when the reply ends in a line that is just a name
  // ("Bobby", "Mike Smith"), not the first word of a sentence
  const lines = own.split('\n').map(s => s.trim()).filter(Boolean);
  const last = lines.length > 1 ? lines[lines.length - 1].replace(/^[-~ ]+/, '') : '';
  const m = last.match(/^([A-Z][a-z]{1,15})(?: [A-Z][a-z'-]{1,20})?\.?$/);
  const NOTNAME = /^(Thanks|Thank|Best|Regards|Cheers|Sent|Yes|No|Sure|Ok|Okay|Hello|Hi)$/;
  const first = m && !NOTNAME.test(m[1]) ? m[1] : 'there';
  let body;
  if (kind === 'bounce' || kind === 'auto reply') body = 'No reply needed (' + kind + ').';
  else if (kind === 'unsubscribe' || kind === 'no') body = 'No reply needed (' + kind + '). The daily digest adds them to suppress.csv and the Instantly blocklist.';
  else body = draft(kind, first, who);
  out.push({ json: { ...j, kind, own, draft: body, who } });
}
return out;
"""

TEXT = ('={{ $json.from }} replied to {{ $json.mailbox }} ({{ $json.kind }}).\n\n'
        '----- their reply -----\n{{ $json.own }}\n-----------------------\n\n'
        '----- DRAFT reply from {{ $json.who }} (not sent) -----\n{{ $json.draft }}\n'
        '-----------------------------------------------\n\n'
        'Nothing has been sent to the lead. To send it, approve the exact words in '
        'chat with Claude; it goes out through send_followups.py.\n'
        'Templates: docs/drafts/reply-templates.md (still pending your approval).\n')


def n8n_key():
    sql = 'select "apiKey" from user_api_keys order by "createdAt" desc limit 1;'
    out = subprocess.run(['sudo', 'docker', 'exec', 'postgres', 'psql', '-U', 'n8n', '-d', 'n8n',
                          '-t', '-A', '-c', sql], capture_output=True, text=True, check=True)
    return [x.strip() for x in out.stdout.splitlines() if x.strip()][0]


NK = n8n_key()


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'X-N8N-API-KEY': NK, 'Content-Type': 'application/json',
                                          'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        sys.exit('n8n %s %s -> %s %s' % (method, path, e.code, e.read().decode()[:400]))


wf = call('GET', '/workflows/%s' % WID)
nodes = [n for n in wf['nodes'] if n['name'] not in ('Draft a reply', 'Email the draft to Ahmed')]
nodes += [
    {'id': 'd1', 'name': 'Draft a reply', 'type': 'n8n-nodes-base.code', 'typeVersion': 2,
     'position': [660, 220], 'parameters': {'jsCode': DRAFT_JS}},
    {'id': 'd2', 'name': 'Email the draft to Ahmed', 'type': 'n8n-nodes-base.emailSend',
     'typeVersion': 2.1, 'position': [880, 220],
     'parameters': {'fromEmail': AHMED, 'toEmail': AHMED,
                    'subject': '=Draft reply: {{ $json.from }} ({{ $json.kind }})',
                    'emailFormat': 'text', 'text': TEXT, 'options': {}},
     'credentials': {'smtp': SMTP_CRED}},
]
conn = wf['connections']
conn['New replies'] = {'main': [[{'node': 'Email the notification', 'type': 'main', 'index': 0},
                                 {'node': 'Draft a reply', 'type': 'main', 'index': 0}]]}
conn['Draft a reply'] = {'main': [[{'node': 'Email the draft to Ahmed', 'type': 'main', 'index': 0}]]}
conn.pop('Email the draft to Ahmed', None)

call('POST', '/workflows/%s/deactivate' % WID)
call('PUT', '/workflows/%s' % WID, {'name': wf['name'], 'nodes': nodes, 'connections': conn,
                                    'settings': wf.get('settings') or {'executionOrder': 'v1'}})
call('POST', '/workflows/%s/activate' % WID)
print('added: Draft a reply -> Email the draft to Ahmed (%s)' % AHMED)
