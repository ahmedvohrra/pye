"""Daily replies digest for Ahmed.

  python pipeline/replies_digest.py collect [--hours 24] [--apply]
      Pull replies from Instantly and sort them. With --apply it also does
      the housekeeping on its own:
        - auto replies and bounces are dropped (counted only)
        - opt-outs and hard no's go to data/suppress.csv and the Instantly
          blocklist, which stops them in every campaign
        - referrals: the new address goes to data/referrals.csv
      Writes build/reports/replies-<date>.json with an empty "draft" on
      every reply that needs an answer.

  (the routine, i.e. Claude, fills in the "draft" fields in that file)

  python pipeline/replies_digest.py render
      Turns the JSON into build/reports/replies-<date>.html, positive
      replies first, then the interested leads and when we last wrote.

Never sends anything to a lead. Drafts are for Ahmed to approve, and
sending stays in send_followups.py.
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402

OUT = os.path.join(ROOT, 'build', 'reports')
DATA = os.path.join(ROOT, 'data')
OURS = ('pyekiosks.com', 'trypye.com', 'getpye.com', 'mypyepos.com')

# first match wins
RULES = [
    ('bounce', r'undeliverable|delivery (status|has failed)|mailer-daemon|address not found|could not be delivered'),
    ('unsubscribe', r'^\W*(stop|unsubscribe|remove)\b|remove (me|us)|please remove\b|take (me|us) off|do not (contact|email)|unsubscribe'),
    ('not now', r'not (right )?now|no immediate need|maybe later|next year|reach out (again )?in|not at this time|in the future'),
    ('auto reply', r'out of (the )?office|auto(matic)? ?reply|not regularly monitored|(thank you|thanks) for (emailing|contacting|reaching)|will respond within|we have received your'),
    ('referral', r'no longer (with|at|part)|forward(ed)? (all|to)|please contact|reach out to|the right person|in charge of'),
    # 'no' must come before 'interested', or "not interested" reads as interested
    ('no', r"\bnot interested\b|\bno thanks?\b|we'?re good|we are good|already have"),
    ('interested', r"\b(interested|tell me more|send (me )?(more|info|pricing)|set up a (call|time)|book|demo|call me|let'?s (talk|chat)|sounds good|how much)\b"),
    ('question', r'\?'),
]
POSITIVE = {'interested', 'question'}
NEEDS_ANSWER = POSITIVE | {'not now', 'other'}
HIDDEN = {'auto reply', 'bounce'}
STOP = {'unsubscribe', 'no'}


def clean(text):
    text = re.split(r'\s+On (?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\w*, |\n\s*On .{5,80}wrote:|\n>|\n-----Original|\n_{5,}|\nFrom: ', text or '')[0]
    text = re.sub(r'\[(https?://|cid:)[^\]]*\]', '', text)
    return ' '.join(text.split())


def classify(text):
    t = text.lower()
    for name, rx in RULES:
        if re.search(rx, t):
            return name
    return 'other'


def thread(email):
    """(last time we wrote, last time they wrote) for a lead, as ISO strings."""
    items = []
    for p in ({'search': email}, {'lead': email}):
        p['limit'] = 50
        items += api('GET', '/api/v2/emails', params=p).get('items', [])
    ours = theirs = None
    # replies sent by hand through send_followups.py do not always show up
    # in Instantly's search, so its log counts too
    log = os.path.join(ROOT, 'build', 'followups-sent.log')
    if os.path.exists(log):
        for line in open(log, encoding='utf-8'):
            f = line.rstrip('\n').split('\t')
            if len(f) > 3 and f[2] == 'SENT' and f[3].lower() == email.lower():
                ours = max(ours or f[0] + 'Z', f[0] + 'Z')
    for e in items:
        frm = (e.get('from_address_email') or '').lower()
        t = e['timestamp_created']
        if frm.endswith(OURS):
            ours = max(ours or t, t)
        elif frm == email.lower():
            theirs = max(theirs or t, t)
    return ours, theirs


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def append_csv(path, row):
    rows = read_csv(path)
    fields = list(rows[0].keys()) if rows else list(row.keys())
    with open(path, 'a', encoding='utf-8', newline='') as f:
        csv.DictWriter(f, fieldnames=fields, extrasaction='ignore').writerow(row)


def stop_lead(rec, today):
    """Opt-out or hard no: suppress.csv plus the Instantly blocklist."""
    done = []
    path = os.path.join(DATA, 'suppress.csv')
    if rec['from'] not in {r['email'].lower() for r in read_csv(path)}:
        append_csv(path, {
            'email': rec['from'],
            'reason': 'opted out' if rec['kind'] == 'unsubscribe' else 'marked do not contact',
            'added_on': today, 'note': 'Replied "%s" to %s on %s (digest)'
            % (rec['text'][:80], rec['to'], rec['received'][:10])})
        done.append('suppress.csv')
    r = api('POST', '/api/v2/block-lists-entries', {'bl_value': rec['from']})
    done.append('Instantly blocklist' if '_error' not in r else
                'blocklist FAILED %s' % r.get('_status'))
    return done


def add_referrals(rec, today):
    path = os.path.join(DATA, 'referrals.csv')
    known = {r['email'].lower() for r in read_csv(path)}
    found = []
    for em in re.findall(r'[\w.+-]+@[\w-]+\.[\w.]+', rec['text']):
        em = em.lower().rstrip('.')
        if em in known:
            found.append(em + ' (already there)')
            continue
        if em == rec['from'] or em.endswith(OURS) or em in found:
            continue
        append_csv(path, {'email': em, 'referred_by': rec['from'], 'replied_on':
                          rec['received'][:10], 'note': rec['text'][:200]})
        found.append(em)
    return found


def collect(hours, apply):
    now = dt.datetime.now(dt.timezone.utc)
    since = (now - dt.timedelta(hours=hours)).strftime('%Y-%m-%dT%H:%M')
    today = dt.date.today().isoformat()
    all_camps = paged('/api/v2/campaigns')
    camps = {c['id']: c['name'].replace('Pye ', '') for c in all_camps}
    live = [c for c in all_camps if c.get('status') in (1, 2) and not c['name'].startswith('ZZ')]
    paused = bool(live) and all(c.get('status') == 2 for c in live)
    items, after = [], None
    while True:
        p = {'limit': 100, 'email_type': 'received', 'sort_order': 'desc'}
        if after:
            p['starting_after'] = after
        r = api('GET', '/api/v2/emails', params=p)
        batch = r.get('items', [])
        items += [e for e in batch if e['timestamp_created'] >= since]
        after = r.get('next_starting_after')
        if not after or not batch or batch[-1]['timestamp_created'] < since:
            break

    replies, hidden = [], {'auto reply': 0, 'bounce': 0}
    for e in items:
        sender = (e.get('from_address_email') or '').lower()
        if sender.endswith(OURS):
            continue
        body = clean((e.get('body') or {}).get('text') or e.get('content_preview') or '')
        # an "Automatic reply:" subject is an auto reply whatever the body says
        if re.match(r'\s*(automatic reply|auto[- ]?reply|out of office)\b', e.get('subject') or '', re.I):
            kind = 'auto reply'
        else:
            kind = classify(body)
        if kind in HIDDEN:
            hidden[kind] += 1
            continue
        rec = {'id': e['id'], 'received': e['timestamp_created'], 'from': sender,
               'to': e.get('eaccount'), 'subject': e.get('subject'),
               'campaign': camps.get(e.get('campaign_id'), ''), 'kind': kind,
               'text': body[:700], 'answered': None, 'draft': '', 'actions': []}
        if kind in NEEDS_ANSWER:
            ours, _ = thread(sender)
            rec['answered'] = bool(ours and ours > rec['received'])
        if apply and kind in STOP:
            rec['actions'] = stop_lead(rec, today)
        if kind == 'referral':
            refs = add_referrals(rec, today) if apply else []
            rec['actions'] = ['added %s to referrals.csv' % ', '.join(refs)] if refs \
                else ['no new address found' if apply else 'not applied']
        replies.append(rec)

    # interested leads: our list plus anyone Instantly marks interested
    interested = read_csv(os.path.join(DATA, 'interested.csv'))
    seen = {r['email'].lower() for r in interested}
    r = api('POST', '/api/v2/leads/list', {'filter': 'FILTER_LEAD_INTERESTED', 'limit': 100})
    for l in r.get('items', []):
        if l['email'].lower() not in seen:
            interested.append({'email': l['email'], 'business': l.get('company_name') or l['email'],
                               'contact': l.get('first_name') or '', 'asked': '',
                               'next_step': 'Marked interested in Instantly, not in our list yet'})
    for i in interested:
        i['last_ours'], i['last_theirs'] = thread(i['email'])

    y = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    daily = api('GET', '/api/v2/campaigns/analytics/daily',
                params={'start_date': y, 'end_date': today})
    accounts = paged('/api/v2/accounts')
    per_camp = api('GET', '/api/v2/campaigns/analytics', params={'start_date': y, 'end_date': today})
    per_camp = [{'name': c.get('campaign_name', ''), 'sent': c.get('emails_sent_count', 0),
                 'bounced': c.get('bounced_count', 0)}
                for c in (per_camp if isinstance(per_camp, list) else [])
                if c.get('emails_sent_count')]
    # drafts in send_followups.py that have not gone out yet
    try:
        import send_followups as SF
        sent_keys = set()
        log = os.path.join(ROOT, 'build', 'followups-sent.log')
        if os.path.exists(log):
            sent_keys = {l.split('\t')[1] for l in open(log, encoding='utf-8') if '\tSENT\t' in l}
        waiting = [{'key': k, 'who': m.get('who', ''), 'to': m.get('to', '')}
                   for k, m in SF.MESSAGES.items() if k not in sent_keys]
        overdue = [{'key': k, 'who': SF.MESSAGES[k].get('who', ''),
                    'send_after': SF.MESSAGES[k]['send_after']} for k in SF.due_keys()]
    except Exception as ex:                                   # never break the digest
        waiting = [{'key': 'error', 'who': 'could not read send_followups.py: %s' % ex, 'to': ''}]
        overdue = []
    # tomorrow's sends, from the same day-by-day model as the weekly runway
    try:
        import runway_report as RR
        _, cap, queue, _, _ = RR.gather()
        # simulate from today, so today's sends are out of the queue, then
        # take the first sending day after today
        tod = dt.date.today()
        fc = next((x for x in RR.simulate(queue, cap, tod) if x['date'] > tod.isoformat()), None)
        tomorrow = {'date': fc['date'], 'new': fc['new'], 'followups': fc['followups'],
                    'total': fc['total'], 'capacity': cap} if fc else None
    except Exception as ex:                                   # never break the digest
        tomorrow = {'error': str(ex)[:120]}
    data = {'date': today, 'since_utc': since, 'replies': replies, 'hidden': hidden,
            'interested': interested, 'campaigns': per_camp, 'waiting': waiting, 'overdue': overdue,
            'tomorrow': tomorrow, 'paused': paused,
            'sending': daily if isinstance(daily, list) else [],
            'mailboxes': [{'email': a['email'], 'status': a.get('status')} for a in accounts]}
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, 'replies-%s.json' % today)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    return path


def ago(iso, now):
    if not iso:
        return 'never'
    d = (now.date() - dt.date.fromisoformat(iso[:10])).days
    when = dt.datetime.fromisoformat(iso[:10]).strftime('%d %b')
    return '%s (%s)' % (when, 'today' if d == 0 else '%d day%s ago' % (d, '' if d == 1 else 's'))


def render(path):
    d = json.load(open(path, encoding='utf-8'))
    e = html.escape
    now = dt.datetime.now(dt.timezone.utc)
    reps = d['replies']
    pos = [r for r in reps if r['kind'] in POSITIVE]
    todo = [r for r in reps if r['kind'] not in POSITIVE and r['kind'] in NEEDS_ANSWER
            and not r['answered']]
    auto = [r for r in reps if r['kind'] in STOP or r['kind'] == 'referral']
    rest = [r for r in reps if r not in pos and r not in todo and r not in auto]

    box = 'border:1px solid #ddd;border-radius:8px;padding:12px;margin:10px 0'

    def card(r, n=None):
        state = '' if r['answered'] is None else (
            '<span style="color:#1a7f37">we already answered</span>' if r['answered']
            else '<span style="color:#c00"><b>waiting for us</b></span>')
        draft = ''
        if r.get('draft'):
            draft = ('<div style="background:#eef6ff;padding:10px;margin-top:8px;border-radius:6px">'
                     '<b>Draft %s</b> &middot; reply "send %s" in Claude to send it as is<br><br>%s</div>'
                     % (n, n, e(r['draft']).replace('\n', '<br>')))
        return ('<div style="%s"><b>%s</b> &middot; %s<br>'
                '<span style="color:#666;font-size:12px">%s &middot; %s</span>'
                '<p style="margin:8px 0;font-size:15px">"%s"</p>%s</div>'
                % (box, e(r['from']), state, e(r['campaign']),
                   ago(r['received'], now), e(clean(r['text'])[:400]), draft))

    n = 0
    pos_html = ''
    for r in pos:
        n += 1 if r.get('draft') else 0
        pos_html += card(r, n)
    todo_html = ''
    for r in todo:
        n += 1 if r.get('draft') else 0
        todo_html += card(r, n)

    irows = ''
    for i in d['interested']:
        stale = i['last_ours'] and (now - dt.datetime.fromisoformat(
            i['last_ours'].replace('Z', '+00:00'))).days >= 5
        irows += ('<tr><td><b>%s</b></td><td%s>%s</td><td>%s</td></tr>'
                  % (e(i['business']), ' style="color:#c00"' if stale else '',
                     ago(i['last_ours'], now), e(i['next_step'])))

    # same address can reply twice in a day: show each action once
    seen, auto_lines = set(), ''
    for r in auto:
        k = (r['kind'], r['from'])
        if k not in seen:
            seen.add(k)
            auto_lines += '<li>%s: %s</li>' % (e(r['kind']), e(r['from']))
    rest_lines = ''.join('<li>%s: %s, "%s"</li>' % (e(r['kind']), e(r['from']), e(r['text'][:120]))
                         for r in rest)
    days = [x for x in d['sending'] if x.get('date')]
    last = days[0] if days else {}            # the window is yesterday and today; [0] is yesterday
    bad = [m['email'] for m in d['mailboxes'] if m['status'] != 1]
    camps = d.get('campaigns', [])
    c_sent = sum(c['sent'] for c in camps)
    c_bnc = sum(c['bounced'] for c in camps)
    worst = [c for c in camps if c['sent'] >= 20 and c['bounced'] / c['sent'] >= 0.02]
    tm = d.get('tomorrow') or {}

    alerts = []
    if d.get('paused'):
        alerts.append('All campaigns are paused. Nothing is sending.')
    if bad:
        alerts.append('Mailbox down: ' + ', '.join(bad))
    if worst:
        alerts.append('High bounces: ' + ', '.join('%s %.1f%%' % (c['name'].replace('Pye ', ''),
                      100.0 * c['bounced'] / c['sent']) for c in worst))
    # An interested lead whose last message is newer than ours is waiting on
    # us. On 24 Nov Mr Gyro's said yes to the trial, the approved reply was
    # lost when the app closed, and nothing flagged it for 7 days.
    for i in d['interested']:
        if i.get('last_theirs') and (not i.get('last_ours') or i['last_theirs'] > i['last_ours']):
            alerts.append('%s replied %s and we have not answered.'
                          % (i['business'], ago(i['last_theirs'], now)))
    for w in d.get('overdue', []):
        alerts.append('Approved reply not sent yet: %s (%s), due since %s UTC.'
                      % (w['key'], w['who'], w['send_after']))
    if last.get('sent') and not last.get('new_leads_contacted'):
        alerts.append('No new leads were started yesterday.')

    send_line = ('Yesterday: <b>%d</b> sent, %d new leads, %d follow-ups%s.' % (
        last.get('sent', 0), last.get('new_leads_contacted', 0),
        max(0, last.get('sent', 0) - last.get('new_leads_contacted', 0)),
        (', bounces %.1f%%' % (100.0 * c_bnc / c_sent)) if c_sent else '')) if last else 'No sends recorded.'
    if tm.get('date'):
        send_line += ' Next sending day (%s): %d new leads, %d follow-ups.' % (
            dt.date.fromisoformat(tm['date']).strftime('%a %d %b'), tm['new'], tm['followups'])
    waiting = [w for w in d.get('waiting', []) if w['key'] != 'error']

    page = f"""<html><body style="font-family:Arial,sans-serif;max-width:620px;color:#222;line-height:1.4">
<h2 style="margin-bottom:2px">Pye daily, {dt.date.fromisoformat(d['date']).strftime('%a %d %b')}</h2>
<p style="color:#666;margin-top:0">{len(pos)} positive, {len(todo)} waiting for us, {len(auto)} handled automatically.</p>
{''.join('<p style="background:#fde8e8;padding:8px;border-radius:6px;margin:6px 0"><b>%s</b></p>' % e(a) for a in alerts)}
{'<h3 style="color:#1a7f37">Positive replies</h3>' + pos_html if pos_html else ''}
{'<h3>Waiting for us</h3>' + todo_html if todo_html else ''}
<h3>Interested leads</h3>
<table cellpadding="6" border="1" style="border-collapse:collapse;width:100%;font-size:13px">
<tr style="background:#f0f0f0"><th align=left>Lead</th><th align=left>Our last email</th><th align=left>Next step</th></tr>
{irows}</table>
<p style="color:#666;font-size:12px">Red: 5 or more days since we last wrote.</p>
<h3>Sending</h3>
<p>{send_line}</p>
{('<p><b>Drafts waiting for your OK:</b> ' + '; '.join('%s (%s)' % (e(w['key']), e(w['who'])) for w in waiting) + '</p>') if waiting else ''}
{('<p><b>Done automatically:</b></p><ul>' + auto_lines + '</ul>') if auto_lines else ''}
{('<p><b>Other</b></p><ul>' + rest_lines + '</ul>') if rest_lines else ''}
<p style="color:#888;font-size:12px">Nothing here was sent to a lead. Made by pipeline/replies_digest.py.</p>
</body></html>"""
    out = path[:-5] + '.html'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(page)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['collect', 'render'])
    ap.add_argument('--hours', type=int, default=24)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--file')
    a = ap.parse_args()
    if a.cmd == 'collect':
        print(collect(a.hours, a.apply))
    else:
        f = a.file or os.path.join(OUT, 'replies-%s.json' % dt.date.today().isoformat())
        print(render(f))


if __name__ == '__main__':
    main()
