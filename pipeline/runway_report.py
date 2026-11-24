"""Weekly runway report: how long the leads in Instantly will last.

Reads every lead in every active campaign, works out which touch each one
gets next and when it falls due, then plays the next weeks forward one
sending day at a time at today's mailbox capacity. Instantly sends due
follow-ups before new leads, so the simulation does the same. That is why a
Monday after a weekend can carry no touch 1s at all (2026-11-16).

Also counts the send-ready leads in the master that are not in Instantly
yet, and the held pools that could be released.

  python pipeline/runway_report.py              # writes build/reports/runway-<date>.html
  python pipeline/runway_report.py --json       # also prints the numbers

Read only. Never changes a campaign or a lead.
"""
import argparse
import collections
import csv
import datetime as dt
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402
from sendable import sendable                              # noqa: E402

OUT = os.path.join(ROOT, 'build', 'reports')
ACTIVE, COMPLETED, BOUNCED = 1, 3, -1
RELEASABLE = {'held pending reputation', 'one contact per business',
              'failed verification (unknown)'}
WARN_DAYS = 10


def campaign_leads(cid):
    out, after = [], None
    while True:
        body = {'campaign': cid, 'limit': 100}
        if after:
            body['starting_after'] = after
        r = api('POST', '/api/v2/leads/list', body)
        if '_error' in r:
            raise RuntimeError('leads/list %s -> %s' % (cid, r))
        out += r.get('items', [])
        after = r.get('next_starting_after')
        if not after:
            return out


def ts_full(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))


def funnel(today):
    """Reached -> replied -> interested, this week and the week before.
    Interested = leads marked interested in Instantly in that window
    (a few interested leads are only in data/interested.csv, not counted)."""
    def window(end):
        start = end - dt.timedelta(days=6)
        d = api('GET', '/api/v2/campaigns/analytics/daily',
                params={'start_date': start.isoformat(), 'end_date': end.isoformat()})
        d = d if isinstance(d, list) else []
        return start, {'reached': sum(x.get('new_leads_contacted', 0) for x in d),
                       'sent': sum(x.get('sent', 0) for x in d),
                       'replies': sum(x.get('unique_replies', 0) for x in d),
                       'auto': sum(x.get('unique_replies_automatic', 0) for x in d)}
    r = api('POST', '/api/v2/leads/list', {'filter': 'FILTER_LEAD_INTERESTED', 'limit': 100})
    marks = [ts_full(l['timestamp_last_interest_change']).date()
             for l in r.get('items', []) if l.get('timestamp_last_interest_change')]
    out = []
    for end in (today, today - dt.timedelta(days=7)):
        start, w = window(end)
        w['interested'] = sum(1 for m in marks if start <= m <= end)
        w['label'] = '%s to %s' % (start.strftime('%d %b'), end.strftime('%d %b'))
        out.append(w)
    return out


def ts(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).date()


def sending_days(start, n):
    d, out = start, []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def gather():
    camps = [c for c in paged('/api/v2/campaigns') if c.get('status') == 1]
    accounts = paged('/api/v2/accounts')
    # only mailboxes that campaigns send from; one warming up on its own
    # (ahmed.vohra@mypyepos.com, for the later revisit campaign) adds nothing
    senders = {e.lower() for c in camps for e in c.get('email_list') or []}
    capacity = sum(a.get('daily_limit') or 0 for a in accounts
                   if a.get('status') == 1 and a['email'].lower() in senders)
    queue = []          # (due_date, step, campaign) for every touch left
    per = []
    emails_in_instantly = set()
    for c in camps:
        steps = c['sequences'][0]['steps']
        delays = [s.get('delay') or 0 for s in steps]
        n_steps = len(steps)
        leads = campaign_leads(c['id'])
        st = collections.Counter()
        left = never = added = 0
        week_ago = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)
        for l in leads:
            emails_in_instantly.add((l.get('email') or '').lower())
            if l.get('timestamp_created') and ts_full(l['timestamp_created']) >= week_ago:
                added += 1
            st[l.get('status')] += 1
            if l.get('status') != ACTIVE:
                continue
            last = ((l.get('status_summary') or {}).get('lastStep') or {})
            if not last.get('stepID'):
                # touches 2-4 hang off the touch 1 date; simulate() adds them
                never += 1
                queue.append((dt.date.min, 0, c['name']))
                left += n_steps
                continue
            k = int(last['stepID'].split('_')[1]) + 1
            due = ts(last['timestamp_executed'])
            for step in range(k, n_steps):
                due += dt.timedelta(days=delays[step - 1])
                queue.append((due, step, c['name']))
                left += 1
        per.append({'name': c['name'], 'leads': len(leads),
                    'active': st[ACTIVE], 'finished': st[COMPLETED],
                    'bounced': st[BOUNCED], 'never_mailed': never,
                    'touches_left': left, 'added_week': added})
    return camps, capacity, queue, per, emails_in_instantly


def simulate(queue, capacity, start):
    """Day by day, follow-ups first, then touch 1s, capped at capacity.

    A new lead's follow-ups only become due once its touch 1 has gone, so
    touch 1s are released into the queue as they are sent.
    """
    followups = sorted(q for q in queue if q[1] > 0)
    new = [q for q in queue if q[1] == 0]
    days = []
    fu = list(followups)
    new_left = len(new)
    chain = []
    d = start
    while (fu or new_left or chain) and len(days) < 120:
        if d.weekday() >= 5:
            d += dt.timedelta(days=1)
            continue
        cap = capacity
        due = [q for q in fu if q[0] <= d] + [q for q in chain if q[0] <= d]
        n_fu = min(cap, len(due))
        sent_fu = sorted(due)[:n_fu]
        for q in sent_fu:
            (fu if q in fu else chain).remove(q)
        cap -= n_fu
        n_new = min(cap, new_left)
        new_left -= n_new
        for _ in range(n_new):
            # delays 3, 4, 7, 7 after touch 1
            chain += [(d + dt.timedelta(days=3), 1, ''),
                      (d + dt.timedelta(days=7), 2, '')
                      ]
        days.append({'date': d.isoformat(), 'followups': n_fu, 'new': n_new,
                     'total': n_fu + n_new, 'new_left': new_left})
        d += dt.timedelta(days=1)
    return days


# Leads Finder (code_crafter/leads-finder) measured about $0.04 a lead with
# an email on multi-unit groups (2026-11). Re-check before quoting to Jegil.
COST_PER_LEAD = 0.04
LEAD_TIME_DAYS = 5      # find, verify, HubSpot check, upload


def _env():
    out = {}
    for path in (os.path.join(ROOT, '.env'), os.path.expanduser('~/.env')):
        if os.path.exists(path):
            for line in open(path, encoding='utf-8'):
                if '=' in line and not line.startswith('#'):
                    k, v = line.strip().split('=', 1)
                    out.setdefault(k, v.strip('"'))
    return out


def credits():
    """Apify money left this cycle and MillionVerifier credits. Read only, free."""
    import requests
    env, apify = _env(), []
    for k in ('APIFY_TOKEN',):
        if not env.get(k):
            continue
        try:
            d = requests.get('https://api.apify.com/v2/users/me/limits',
                             params={'token': env[k]}, timeout=30).json()['data']
            cap = d['limits']['maxMonthlyUsageUsd']
            used = d['current']['monthlyUsageUsd']
            apify.append({'account': k, 'left': max(cap - used, 0), 'cap': cap,
                          'resets': d['monthlyUsageCycle']['endAt'][:10]})
        except Exception as ex:                          # noqa: BLE001
            apify.append({'account': k, 'error': str(ex)[:80]})
    mv = None
    if env.get('MILLIONVERIFIER_API_KEY'):
        try:
            mv = requests.get('https://api.millionverifier.com/api/v3/credits',
                              params={'api': env['MILLIONVERIFIER_API_KEY']},
                              timeout=30).json().get('credits')
        except Exception:                                # noqa: BLE001
            pass
    left = sum(a.get('left', 0) for a in apify)
    return {'apify': apify, 'apify_left': left, 'mv_credits': mv,
            'est_leads': int(left / COST_PER_LEAD)}


def master_pools(in_instantly):
    path = os.path.join(ROOT, 'master_with_copy.csv')
    ready_not_up = 0
    held = collections.Counter()
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            email = (r.get('email') or '').lower()
            if sendable(r):
                if email and email not in in_instantly:
                    ready_not_up += 1
                continue
            if not (r.get('sequence') or '').strip():
                continue
            if not (r.get('icp_verdict') or '').startswith('pass'):
                continue
            reasons = {p.strip() for p in (r.get('blocked_reason') or '').split(';')
                       if p.strip()}
            if reasons and reasons <= RELEASABLE and email not in in_instantly:
                for p in reasons:
                    held[p] += 1
    return ready_not_up, held


def render(today, capacity, per, days, ready, held, cr, fun=None):
    tot_left = sum(p['touches_left'] for p in per)
    tot_never = sum(p['never_mailed'] for p in per)
    last_new = next((x['date'] for x in days if x['new_left'] == 0 and x['new']), None)
    if tot_never == 0:
        last_new = 'already'
    end = days[-1]['date'] if days else today.isoformat()
    week = days[:5]
    # sending days from today until the last touch 1 goes out
    idx = [i for i, x in enumerate(days) if x['new'] > 0]
    new_days_left = idx[-1] + 1 if idx else 0
    warn = new_days_left < WARN_DAYS
    if new_days_left <= WARN_DAYS:
        verdict = ('<b style="color:#c00">Yes, find more now.</b> Touch 1s run out in %d '
                   'sending days, and finding, verifying and uploading takes about %d.'
                   % (new_days_left, LEAD_TIME_DAYS))
    else:
        verdict = ('<b style="color:#1a7f37">Not yet.</b> %d sending days of touch 1s are '
                   'already queued. New leads now would only wait in line. Start again when '
                   'this drops to %d.' % (new_days_left, WARN_DAYS))
    apify_rows = ''.join(
        '<li>%s: $%.2f left of $%d, resets %s</li>' % (a['account'], a['left'], a['cap'], a['resets'])
        if 'left' in a else '<li>%s: could not read (%s)</li>' % (a['account'], e(a['error']))
        for a in cr['apify'])
    e = html.escape
    rows = ''.join(
        '<tr><td>%s</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td></tr>'
        % (e(p['name'].replace('Pye ', '')), p['active'], p['never_mailed'],
           p['touches_left'], p['finished'])
        for p in sorted(per, key=lambda p: -p['touches_left']))
    wk = ''.join(
        '<tr><td>%s</td><td>%d</td><td>%d</td><td>%d</td></tr>'
        % (dt.date.fromisoformat(x['date']).strftime('%a %d %b'), x['new'],
           x['followups'], x['total'])
        for x in week)
    heldtxt = ', '.join('%s %d' % (k, v) for k, v in held.most_common()) or 'none'
    fun_html = ''
    if fun:
        def pct(a, b):
            return '%.1f%%' % (100.0 * a / b) if b else '-'
        frows = ''.join(
            '<tr><td>%s</td><td>%d</td><td>%d</td><td>%d (%s)</td><td>%d</td><td>%d (%s)</td></tr>'
            % (('This week, ' if i == 0 else 'Week before, ') + w['label'], w['sent'], w['reached'],
               w['replies'], pct(w['replies'], w['reached']), w['auto'],
               w['interested'], pct(w['interested'], w['reached']))
            for i, w in enumerate(fun))
        fun_html = ('<h3>This week vs last week</h3>'
                    '<table cellpadding="5" border="1" style="border-collapse:collapse;width:100%;font-size:13px">'
                    '<tr style="background:#eee"><th align=left>Week</th><th>Emails sent</th>'
                    '<th>New leads reached</th><th>Replies</th><th>Auto replies</th>'
                    '<th>Interested</th></tr>' + frows + '</table>'
                    '<p style="color:#888;font-size:12px">Replies and interested as a share of new leads '
                    'reached that week. Interested counts leads marked interested in Instantly that week.</p>')
    added = [p for p in per if p.get('added_week')]
    add_html = ('<h3>New leads added this week</h3><p>'
                + ('<b>%d</b> uploaded in the last 7 days: ' % sum(p['added_week'] for p in added)
                   + ', '.join('%s %d' % (e(p['name'].replace('Pye ', '')), p['added_week'])
                               for p in sorted(added, key=lambda p: -p['added_week']))
                   if added else '<b style="color:#c00">None.</b> Nothing new went into Instantly this week.')
                + '</p>')
    bl = cr.get('blacklist') or {}
    bl_html = ('<h3>Domain blacklist (SURBL)</h3><p>' + '<br>'.join(
        '%s: %s' % (d, ('<b style="color:#c00">%s</b>' % e(s)) if s.startswith('LISTED')
                    else ('<b style="color:#1a7f37">clean</b>' if s == 'clean' else e(s)))
        for d, s in bl.items())
        + '<br><span style="color:#888;font-size:12px">pyekiosks.com stays out of campaigns '
          '(warmup only) until it shows clean.</span></p>') if bl else ''
    return f"""<html><body style="font-family:Arial,sans-serif;max-width:640px;color:#222">
<h2 style="margin-bottom:4px">Pye runway, week of {today.strftime('%d %b %Y')}</h2>
<p style="color:#666;margin-top:0">Capacity {capacity} emails a sending day (Mon-Fri). Follow-ups go first.</p>
{'<p style="background:#fde8e8;padding:10px;border-radius:6px"><b>Warning:</b> only %d sending days of new leads left. Upload or release more.</p>' % new_days_left if warn else ''}
<table cellpadding="6" style="border-collapse:collapse;background:#f6f6f6;border-radius:6px;width:100%">
<tr><td><b>{tot_left:,}</b><br>touches left</td><td><b>{tot_never:,}</b><br>leads not mailed yet</td>
<td><b>{new_days_left}</b><br>sending days of new leads</td></tr>
<tr><td colspan="3">Last touch 1 goes out: <b>{e(str(last_new))}</b>. Every touch finished by: <b>{e(end)}</b>.</td></tr></table>
{fun_html}
{add_html}
{bl_html}
<h3>Next 5 sending days</h3>
<table cellpadding="5" border="1" style="border-collapse:collapse;width:100%"><tr style="background:#eee">
<th align=left>Day</th><th>Touch 1</th><th>Follow-ups</th><th>Total</th></tr>{wk}</table>
<h3>Per campaign</h3>
<table cellpadding="5" border="1" style="border-collapse:collapse;width:100%;font-size:13px"><tr style="background:#eee">
<th align=left>Campaign</th><th>Active</th><th>Not mailed</th><th>Touches left</th><th>Finished</th></tr>{rows}</table>
<h3>Should we find more leads now?</h3>
<p>{verdict}</p>
<ul>{apify_rows}
<li>Apify left in total: <b>${cr['apify_left']:.2f}</b>, about <b>{cr['est_leads']}</b> leads with an email
at ${COST_PER_LEAD:.2f} each (Leads Finder, multi-unit groups; fewer survive verification and the ICP check)</li>
<li>MillionVerifier credits: <b>{cr['mv_credits'] if cr['mv_credits'] is not None else 'unknown'}</b></li></ul>
<h3>Not in Instantly yet</h3>
<p>Send-ready in the master, not uploaded: <b>{ready}</b><br>
Held pools that could be released: {e(heldtxt)}</p>
<p style="color:#888;font-size:12px">Forecast assumes today's capacity and that every active lead gets all 3 touches
(replies stop a sequence early, so real numbers run a little lower). Made by pipeline/runway_report.py.</p>
</body></html>"""


SENDING_DOMAINS = ('trypye.com', 'getpye.com', 'pyekiosks.com')


def blacklist():
    """SURBL check of the sending domains (pyekiosks.com listed ABUSE since Nov 2026).
    SURBL answers 127.0.0.x when listed, NXDOMAIN when clean. Public resolver
    9.9.9.9 is used because SURBL refuses some big resolvers."""
    try:
        import dns.resolver
    except ImportError:
        return {d: 'not checked (dnspython missing)' for d in SENDING_DOMAINS}
    r = dns.resolver.Resolver(configure=False)
    r.nameservers, r.lifetime = ['9.9.9.9'], 10
    out = {}
    for d in SENDING_DOMAINS:
        try:
            out[d] = 'LISTED (%s)' % r.resolve(d + '.multi.surbl.org', 'A')[0].to_text()
        except dns.resolver.NXDOMAIN:
            out[d] = 'clean'
        except Exception as ex:
            out[d] = 'not checked (%s)' % type(ex).__name__
    return out


def build(today=None):
    today = today or dt.date.today()
    camps, capacity, queue, per, in_inst = gather()
    days = simulate(queue, capacity, today)
    ready, held = master_pools(in_inst)
    cr = credits()
    cr['blacklist'] = blacklist()
    page = render(today, capacity, per, days, ready, held, cr, funnel(today))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, 'runway-%s.html' % today.isoformat())
    with open(path, 'w', encoding='utf-8') as f:
        f.write(page)
    summary = {'capacity': capacity, 'touches_left': sum(p['touches_left'] for p in per),
               'never_mailed': sum(p['never_mailed'] for p in per),
               'ready_not_uploaded': ready, 'held': dict(held),
               'next_week': days[:5], 'credits': cr, 'path': path}
    return path, page, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    path, _, summary = build()
    print(path)
    if a.json:
        print(json.dumps(summary, indent=1, default=str))


if __name__ == '__main__':
    main()
