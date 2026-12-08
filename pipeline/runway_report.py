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
    # active and paused campaigns: a pause (holiday) must not empty the report
    camps = [c for c in paged('/api/v2/campaigns') if c.get('status') in (1, 2)]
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


def render(today, capacity, per, days, ready, held, cr, fun=None, deliv_html='', paused=False):
    e = html.escape
    tot_left = sum(p['touches_left'] for p in per)
    tot_never = sum(p['never_mailed'] for p in per)
    end = days[-1]['date'] if days else '-'
    idx = [i for i, x in enumerate(days) if x['new'] > 0]
    new_days_left = idx[-1] + 1 if idx else 0
    if paused:
        verdict = '<b style="color:#c00">Campaigns are paused.</b> Nothing sends until they are resumed.'
    elif new_days_left <= WARN_DAYS:
        verdict = ('<b style="color:#c00">Find more leads now.</b> New leads run out in %d sending days; '
                   'finding and uploading takes about %d.' % (new_days_left, LEAD_TIME_DAYS))
    else:
        verdict = ('<b style="color:#1a7f37">No new leads needed yet.</b> %d sending days of new leads '
                   'are queued.' % new_days_left)
    week = days[:5]
    nxt = 'Next 5 sending days: %d new leads, %d follow-ups.' % (
        sum(x['new'] for x in week), sum(x['followups'] for x in week)) if week else ''
    fun_html = ''
    if fun:
        def pct(a, b):
            # a reply rate on a handful of new leads (holiday week) means nothing
            return '%.1f%%' % (100.0 * a / b) if b >= 50 else '-'
        fun_html = ('<h3>This week vs last</h3>'
                    '<table cellpadding="5" border="1" style="border-collapse:collapse;width:100%;font-size:13px">'
                    '<tr style="background:#eee"><th align=left>Week</th><th>Sent</th><th>New leads</th>'
                    '<th>Replies</th><th>Interested</th></tr>' + ''.join(
                        '<tr><td>%s</td><td>%d</td><td>%d</td><td>%d (%s)</td><td>%d</td></tr>'
                        % (w['label'], w['sent'], w['reached'], w['replies'], pct(w['replies'], w['reached']),
                           w['interested']) for w in fun) + '</table>')
    added = sum(p.get('added_week', 0) for p in per)
    releasable = sum(held.values())
    rows = ''.join('<tr><td>%s</td><td>%d</td><td>%d</td></tr>'
                   % (e(p['name'].replace('Pye ', '')), p['never_mailed'], p['touches_left'])
                   for p in sorted(per, key=lambda p: -p['touches_left']) if p['touches_left'])
    mv = cr['mv_credits'] if cr['mv_credits'] is not None else '?'
    return f"""<html><body style="font-family:Arial,sans-serif;max-width:640px;color:#222;line-height:1.4">
<h2 style="margin-bottom:4px">Pye weekly, {today.strftime('%d %b %Y')}</h2>
<p style="margin-top:0">{verdict}</p>
<table cellpadding="6" style="border-collapse:collapse;background:#f6f6f6;width:100%">
<tr><td><b>{tot_never:,}</b><br>leads not mailed yet</td><td><b>{tot_left:,}</b><br>emails left to send</td>
<td><b>{capacity}</b><br>emails a day</td></tr></table>
<p style="color:#666;font-size:13px">{nxt} Last email goes out {e(end)}.</p>
{fun_html}
{deliv_html}
<h3>Leads</h3>
<p>Added to Instantly this week: <b>{added}</b>{'' if added else ' <b style="color:#c00">(none)</b>'}.<br>
Ready in the master, not uploaded: <b>{ready}</b>. Could be released: <b>{releasable}</b>.<br>
Apify left: <b>${cr['apify_left']:.2f}</b>. MillionVerifier credits: <b>{mv}</b>.</p>
<h3>Per campaign</h3>
<table cellpadding="5" border="1" style="border-collapse:collapse;width:100%;font-size:13px"><tr style="background:#eee">
<th align=left>Campaign</th><th>Not mailed</th><th>Emails left</th></tr>{rows}</table>
<p style="color:#888;font-size:12px">Made by pipeline/runway_report.py.</p>
</body></html>"""


def blacklist():
    """Kept for client_weekly.py: {domain: 'clean' | 'LISTED (SURBL, ...)' | 'not checked'}.
    The full check lives in deliverability.py."""
    import deliverability
    out = {}
    for d, v in deliverability.blacklists().items():
        out[d] = ('LISTED (%s)' % ', '.join(v['listed'])) if v['listed'] else 'clean'
    return out


def other_campaign_emails(skip_ids):
    """Emails in every campaign gather() skips (completed, draft, HOLD).
    Without them 'ready, not uploaded' said 602 on 2026-12-07 when only 1 was:
    the rest were already mailed in completed campaigns or held as catch-alls."""
    out = set()
    for c in paged('/api/v2/campaigns'):
        if c['id'] not in skip_ids:
            out |= {(x.get('email') or '').lower() for x in campaign_leads(c['id'])}
    return out


def build(today=None):
    today = today or dt.date.today()
    camps, capacity, queue, per, in_inst = gather()
    days = simulate(queue, capacity, today)
    ready, held = master_pools(in_inst | other_campaign_emails({c['id'] for c in camps}))
    cr = credits()
    try:
        import deliverability
        deliv_html = deliverability.render(deliverability.status(today))
    except Exception as ex:                       # never break the weekly email
        deliv_html = '<h3>Deliverability</h3><p>Could not check (%s).</p>' % html.escape(str(ex)[:100])
    paused = bool(camps) and all(c.get('status') == 2 for c in camps)
    page = render(today, capacity, per, days, ready, held, cr, funnel(today), deliv_html, paused)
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
