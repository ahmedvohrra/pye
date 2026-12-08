"""Deliverability status for the weekly email (Ahmed, 2026-11-28).

One read-only, free check of everything that tells us whether mail lands:
  - blacklists: SURBL, Spamhaus DBL, URIBL for each sending domain
  - mailboxes: status, warmup, daily limit (Instantly)
  - bounces: last 7 days (Instantly campaign analytics)
  - DMARC: last 7 days, from Postmark's free digest API (tokens in .env)
  - inbox placement: the latest Instantly seed test, if one was run

  python pipeline/deliverability.py        # prints the dict
Used by runway_report.py (weekly). Never changes anything.
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from instantly_api import api, paged                       # noqa: E402

DOMAINS = ('trypye.com', 'getpye.com', 'pyekiosks.com')
HELD = {'pyekiosks.com'}          # SURBL ABUSE since Nov 2026, warmup only
LISTS = (('SURBL', 'multi.surbl.org', '9.9.9.9'),       # SURBL refuses some big resolvers
         ('Spamhaus', 'dbl.spamhaus.org', None),        # Spamhaus refuses public resolvers
         ('URIBL', 'multi.uribl.com', None))
FORWARDERS = ('inkyphishfence.com', 'ppe-hosted.com', 'cloud-sec-av.com', 'outbound.protection.outlook.com',
              'mimecast', 'barracuda', 'pphosted.com', 'messagelabs', 'proofpoint')
DMARC_TOKENS = {'trypye.com': 'POSTMARK_DMARC_TOKEN_TRYPYE', 'getpye.com': 'POSTMARK_DMARC_TOKEN_GETPYE'}


def _env():
    out = {}
    for path in (os.path.join(ROOT, '.env'), os.path.expanduser('~/.env')):
        if os.path.exists(path):
            for line in open(path, encoding='utf-8'):
                if '=' in line and not line.startswith('#'):
                    k, v = line.strip().split('=', 1)
                    out.setdefault(k, v.strip('"'))
    return out


def blacklists():
    try:
        import dns.resolver as R
    except ImportError:
        return {}
    out = {}
    for d in DOMAINS:
        hits, unknown = [], []
        for name, zone, ns in LISTS:
            r = R.Resolver(configure=not ns)
            if ns:
                r.nameservers = [ns]
            r.lifetime = 10
            try:
                a = r.resolve('%s.%s' % (d, zone), 'A')[0].to_text()
                # 127.255.255.x (Spamhaus) / 127.0.0.1 (URIBL) mean "query refused", not listed
                (unknown if a.startswith('127.255.') or a == '127.0.0.1' else hits).append(name)
            except R.NXDOMAIN:
                pass
            except Exception:
                unknown.append(name)
        out[d] = {'listed': hits, 'unchecked': unknown}
    return out


LINK_SITE = 'lp.mypyepos.com'      # every Step 3 links here (added 2026-11-30)
SPAM_WORDS = ('casino', 'slot', 'vegashero', 'jokabet', 'r2pbet', 'winomania', 'free-spins', 'bonus')


def link_site():
    """The landing page our emails link to: Google Safe Browsing, URL blacklists for its
    registrable domain, and casino posts left in its sitemap (79 found 2026-11-30)."""
    import re
    import requests
    out = {'site': LINK_SITE}
    try:   # Google's own Transparency Report endpoint: 1 = no unsafe content, 2+ = flagged
        t = requests.get('https://transparencyreport.google.com/transparencyreport/api/v3/safebrowsing/status',
                         params={'site': LINK_SITE}, headers={'User-Agent': 'Mozilla/5.0'}, timeout=30).text
        code = json.loads(t.split('\n', 1)[1])[0][1]
        out['safe_browsing'] = 'clean' if code == 1 else 'FLAGGED (%s)' % code
    except Exception as ex:
        out['safe_browsing'] = 'unchecked (%s)' % type(ex).__name__
    try:
        import dns.resolver as R
        hits = []
        for name, zone, ns in LISTS:
            r = R.Resolver(configure=not ns)
            if ns:
                r.nameservers = [ns]
            r.lifetime = 10
            try:
                a = r.resolve('mypyepos.com.%s' % zone, 'A')[0].to_text()
                if not (a.startswith('127.255.') or a == '127.0.0.1'):
                    hits.append(name)
            except R.NXDOMAIN:
                pass
            except Exception:
                pass
        out['listed'] = hits
    except ImportError:
        out['listed'] = None
    try:
        h = {'User-Agent': 'Mozilla/5.0'}
        locs, todo = set(), ['https://%s/sitemap_index.xml' % LINK_SITE]
        while todo:
            x = requests.get(todo.pop(), headers=h, timeout=30).text
            for loc in re.findall(r'<loc>(.*?)</loc>', x):
                (todo.append(loc) if loc.endswith('.xml') and len(locs) < 2000 else locs.add(loc))
        out['spam_posts'] = sum(1 for u in locs if any(w in u.lower() for w in SPAM_WORDS))
    except Exception as ex:
        out['spam_posts'] = 'unchecked (%s)' % type(ex).__name__
    return out


def mailboxes():
    rows = []
    for a in paged('/api/v2/accounts'):
        if a['email'].split('@')[1] in DOMAINS:
            rows.append({'email': a['email'], 'ok': a.get('status') == 1,
                         'warmup': a.get('warmup_status') == 1,
                         'score': a.get('stat_warmup_score'), 'limit': a.get('daily_limit')})
    return rows


def held_in_campaigns():
    """Campaigns other than 'Pye FU-pyekiosks ...' that list a held-domain mailbox.
    Those can start new leads from a blacklisted domain (D-opening named did, 1 Dec)."""
    return sorted(c['name'] for c in paged('/api/v2/campaigns')
                  if not c['name'].startswith('Pye FU-pyekiosks')
                  and any(e.lower().split('@')[-1] in HELD for e in c.get('email_list') or []))


def bounces(today):
    r = api('GET', '/api/v2/campaigns/analytics',
            params={'start_date': (today - dt.timedelta(days=6)).isoformat(), 'end_date': today.isoformat()})
    r = r if isinstance(r, list) else []
    sent = sum(c.get('emails_sent_count') or 0 for c in r if not c['campaign_name'].startswith('ZZ'))
    bounced = sum(c.get('bounced_count') or 0 for c in r if not c['campaign_name'].startswith('ZZ'))
    return {'sent': sent, 'bounced': bounced}


def dmarc(today):
    import requests
    env, out = _env(), {}
    for d, key in DMARC_TOKENS.items():
        tok = env.get(key)
        if not tok:
            out[d] = {'error': 'no token'}
            continue
        h = {'X-Api-Token': tok, 'Accept': 'application/json'}
        try:
            reps = requests.get('https://dmarc.postmarkapp.com/records/my/reports', headers=h, timeout=30,
                                params={'from': (today - dt.timedelta(days=7)).isoformat(),
                                        'to': today.isoformat()}).json().get('entries', [])
            total = passed = 0
            bad_ips = set()
            for rep in reps:
                for rec in requests.get('https://dmarc.postmarkapp.com/records/my/reports/%s' % rep['id'],
                                        headers=h, timeout=30).json().get('records', []):
                    n = rec.get('count') or 0
                    total += n
                    if 'pass' in (rec.get('policy_evaluated_dkim'), rec.get('policy_evaluated_spf')):
                        passed += n
                    # a lead's own security filter or mail forward re-sending our email fails
                    # DMARC by design (seen 2026-11-28: INKY, Proofpoint, cloud-sec-av, M365
                    # forwards). Only a sender outside that list could be someone spoofing us.
                    elif not any(f in (rec.get('host_name') or '') for f in FORWARDERS):
                        bad_ips.add(rec.get('source_ip'))
            out[d] = {'reports': len(reps), 'messages': total, 'passed': passed, 'failing_sources': len(bad_ips)}
        except Exception as ex:
            out[d] = {'error': type(ex).__name__}
    return out


def placement():
    path = os.path.join(ROOT, 'build', 'instantly_placement.json')
    if not os.path.exists(path):
        return None
    tid = json.load(open(path))['id']
    cache = os.path.join(ROOT, 'build', 'instantly_placement_result.json')
    if os.path.exists(cache):                     # a finished test never changes; reading it takes minutes
        c = json.load(open(cache))
        if c.get('id') == tid:
            return c['result']
    rows = paged('/api/v2/inbox-placement-analytics', {'test_id': tid})
    esp = {1: 'Google', 2: 'Outlook'}
    agg = {}
    for x in rows:
        k = esp.get(x.get('recipient_esp'), 'Other')
        a = agg.setdefault(k, [0, 0])
        a[0] += 1
        a[1] += 0 if x.get('is_spam') else 1
    date = min((x.get('timestamp_created') or '')[:10] for x in rows) if rows else ''
    result = {'date': date, 'by_esp': agg}
    if api('GET', '/api/v2/inbox-placement-tests/%s' % tid).get('status') == 3:     # 3 = completed
        json.dump({'id': tid, 'result': result}, open(cache, 'w'))
    return result


def status(today=None):
    today = today or dt.date.today()
    out = {}
    for k, f in (('blacklists', blacklists), ('link_site', link_site), ('mailboxes', mailboxes),
                 ('held_in_campaigns', held_in_campaigns), ('bounces', lambda: bounces(today)),
                 ('dmarc', lambda: dmarc(today)), ('placement', placement)):
        try:
            out[k] = f()
        except Exception as ex:                    # one failed check never breaks the email
            out[k] = {'error': str(ex)[:100]}
    return out


def render(s):
    """Compact HTML block. Green when fine, red only for what needs action."""
    import html
    e = html.escape
    G, R = '<b style="color:#1a7f37">%s</b>', '<b style="color:#c00">%s</b>'
    lines = []
    bl = s.get('blacklists') or {}
    if 'error' not in bl:
        for d, v in bl.items():
            if v['listed']:
                lines.append('%s: ' % d + R % ('listed on ' + ', '.join(v['listed']))
                             + (' (held, warmup only)' if d in HELD else ''))
            else:
                lines.append('%s: ' % d + G % 'not blacklisted'
                             + (' (unchecked: %s)' % ', '.join(v['unchecked']) if v['unchecked'] else ''))
    ls = s.get('link_site') or {}
    if ls and 'error' not in ls:
        sb = ls.get('safe_browsing', '')
        lst = ls.get('listed')
        sp = ls.get('spam_posts')
        lines.append('Email link site %s: Google Safe Browsing %s, %s, %s.' % (
            ls['site'],
            (G if sb == 'clean' else R) % e(sb),
            (G % 'not blacklisted') if lst == [] else (R % ('listed on ' + ', '.join(lst))) if lst else 'blacklists unchecked',
            (G % 'no casino posts') if sp == 0 else (R % ('%d casino posts still on the site' % sp))
            if isinstance(sp, int) else 'casino posts unchecked'))
    mb = s.get('mailboxes') or []
    if isinstance(mb, list) and mb:
        down = [m['email'] for m in mb if not m['ok'] or not m['warmup']]
        low = [m['email'] for m in mb if (m['score'] or 0) < 90]
        limits = sorted({m['limit'] for m in mb if m['email'].split('@')[1] not in HELD})
        lines.append('Mailboxes: %d, limit %s a day each, warmup score lowest %s. %s' % (
            len(mb), '/'.join(map(str, limits)), min((m['score'] or 0) for m in mb),
            (R % ('Problem: ' + ', '.join(down + low))) if down or low else G % 'all healthy'))
    hc = s.get('held_in_campaigns')
    if isinstance(hc, list):
        lines.append('pyekiosks.com mailboxes: ' + (
            R % ('in %s, can start new leads. Remove them.' % ', '.join(map(e, hc))) if hc
            else G % 'follow-up campaigns only'))
    b = s.get('bounces') or {}
    if b.get('sent'):
        p = 100.0 * b['bounced'] / b['sent']
        lines.append('Bounces, last 7 days: %d of %d (%s). Keep under 2%%.' % (
            b['bounced'], b['sent'], (R if p >= 2 else G) % ('%.1f%%' % p)))
    for d, v in (s.get('dmarc') or {}).items():
        if not isinstance(v, dict) or v.get('error') or not v.get('messages'):
            lines.append('DMARC %s: no reports yet' % d + (' (%s)' % e(v['error']) if isinstance(v, dict) and v.get('error') else ''))
            continue
        p = 100.0 * v['passed'] / v['messages']
        lines.append('DMARC %s: %s of %d emails pass%s.' % (
            d, (G if p >= 95 else R) % ('%.0f%%' % p), v['messages'],
            (', ' + R % ('%d unknown senders failing, check for spoofing' % v['failing_sources']))
            if v['failing_sources'] else ' (the rest are leads\' spam filters re-sending it, normal)'))
    pl = s.get('placement')
    if isinstance(pl, dict) and pl.get('by_esp'):
        parts = ['%s %.0f%%' % (k, 100.0 * v[1] / v[0]) for k, v in sorted(pl['by_esp'].items()) if v[0]]
        lines.append('Inbox placement (Instantly test, %s): %s. Next test due 8 Dec.' % (pl['date'], ', '.join(parts)))
    return '<h3>Deliverability</h3><p>' + '<br>'.join(lines) + '</p>'


if __name__ == '__main__':
    print(json.dumps(status(), indent=1, default=str))
