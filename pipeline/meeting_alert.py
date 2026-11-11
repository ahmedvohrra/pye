"""Post to Slack #pye-replies when a campaign lead books a meeting.

Bookings happen on Jegil's HubSpot link and never touch Instantly, so the
Instantly -> Slack reply alert cannot see them. This polls HubSpot for new
meetings, keeps only the ones whose contact is a campaign lead, and posts
to the same Slack webhook the reply alert uses.

A contact counts as a campaign lead when
  1. its email is a lead in any Instantly campaign, or
  2. it is in ALIASES: someone who booked from a different inbox than the
     one we mailed (Jasraj Deol booked from a personal address).
Everything else on Jegil's calendar (resellers, partners) stays quiet.

WHERE THIS RUNS
    On the Oracle box under cron, every 15 minutes, so it does not depend
    on Ahmed's laptop being on:

      */15 * * * * python3 /home/ubuntu/pye/meeting_alert.py /home/ubuntu/pye/.env

    The env file (chmod 600) holds HUBSPOT_TOKEN, INSTANTLY_API_KEY and
    SLACK_WEBHOOK_URL. The HubSpot token is read-only.

STATE
    Seen meeting ids and the last check time sit in meeting_alert_state.json
    beside the script. An id is recorded only after Slack accepts the post,
    so a failed post is retried on the next run. The first run looks back
    one hour only, so it does not flood the channel with old meetings.

    python3 meeting_alert.py ENVFILE              normal run
    python3 meeting_alert.py ENVFILE --dry-run    print, post nothing, save nothing
    python3 meeting_alert.py ENVFILE --since 2026-10-29 --dry-run
"""
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, 'meeting_alert_state.json')

# booked from another inbox -> the address we actually mailed
ALIASES = {
    'jasrajdeol265@gmail.com': 'rajdeol73@gmail.com',
}

UTC = datetime.timezone.utc
PKT = datetime.timezone(datetime.timedelta(hours=5))


def load_env(path):
    env = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    for k in ('HUBSPOT_TOKEN', 'INSTANTLY_API_KEY', 'SLACK_WEBHOOK_URL'):
        if not env.get(k):
            sys.exit('%s missing from %s' % (k, path))
    return env


def http(method, url, headers=None, body=None, tries=5):
    data = json.dumps(body).encode() if body is not None else None
    # Instantly sits behind Cloudflare, which refuses urllib's default
    # "Python-urllib" agent with error 1010
    h = {'Content-Type': 'application/json', 'Accept': 'application/json',
         'User-Agent': 'pye-meeting-alert/1.0'}
    h.update(headers or {})
    for i in range(tries):
        req = urllib.request.Request(url, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                raw = r.read().decode() or '{}'
                try:
                    return json.loads(raw)
                except ValueError:
                    return {'_raw': raw}
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(3 * (i + 1))
                continue
            raise SystemExit('%s %s -> %s %s' % (method, url.split('?')[0],
                                                 e.code, e.read()[:300]))
        except (urllib.error.URLError, TimeoutError):
            time.sleep(3 * (i + 1))
    raise SystemExit('%s %s failed after %d tries' % (method, url, tries))


def ts(ms_or_iso):
    """HubSpot sends epoch ms or ISO strings depending on the property."""
    s = str(ms_or_iso or '')
    if not s:
        return None
    if s.isdigit():
        return datetime.datetime.fromtimestamp(int(s) / 1000, UTC)
    return datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))


def when(dt):
    if not dt:
        return 'time not set'
    et = dt.astimezone(datetime.timezone(datetime.timedelta(hours=-5)))
    return '%s ET  /  %s PKT' % (et.strftime('%a %d %b, %I:%M %p'),
                                 dt.astimezone(PKT).strftime('%a %d %b, %I:%M %p'))


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__.strip().splitlines()[0])
    env = load_env(args[0])
    dry = '--dry-run' in args
    since_arg = args[args.index('--since') + 1] if '--since' in args else None

    state = {'seen': [], 'last': None}
    if os.path.exists(STATE):
        state = json.load(open(STATE, encoding='utf-8'))
    now = datetime.datetime.now(UTC)
    if since_arg:
        since = datetime.datetime.strptime(since_arg, '%Y-%m-%d').replace(tzinfo=UTC)
    elif state.get('last'):
        # overlap the last window so a meeting created mid-run is not missed;
        # the seen list stops it posting twice
        since = ts(state['last']) - datetime.timedelta(minutes=30)
    else:
        since = now - datetime.timedelta(hours=1)
    seen = set(state.get('seen') or [])

    hs = {'Authorization': 'Bearer ' + env['HUBSPOT_TOKEN']}
    meetings, after = [], None
    while True:
        body = {'filterGroups': [{'filters': [{
                    'propertyName': 'hs_createdate', 'operator': 'GTE',
                    'value': str(int(since.timestamp() * 1000))}]}],
                'properties': ['hs_meeting_title', 'hs_meeting_start_time',
                               'hs_createdate'],
                'sorts': [{'propertyName': 'hs_createdate',
                           'direction': 'ASCENDING'}],
                'limit': 100}
        if after:
            body['after'] = after
        d = http('POST', 'https://api.hubapi.com/crm/v3/objects/meetings/search',
                 hs, body)
        meetings += d.get('results') or []
        after = ((d.get('paging') or {}).get('next') or {}).get('after')
        if not after:
            break

    ins = {'Authorization': 'Bearer ' + env['INSTANTLY_API_KEY']}
    campaigns = None
    posted = 0
    for m in meetings:
        if m['id'] in seen:
            continue
        a = http('GET', 'https://api.hubapi.com/crm/v4/objects/meetings/%s'
                        '/associations/contacts' % m['id'], hs)
        cids = [str(x['toObjectId']) for x in a.get('results') or []]
        if not cids:
            continue
        c = http('POST', 'https://api.hubapi.com/crm/v3/objects/contacts/batch/read',
                 hs, {'properties': ['email', 'firstname', 'lastname', 'company'],
                      'inputs': [{'id': x} for x in cids]})
        hit = None
        for p in [x.get('properties') or {} for x in c.get('results') or []]:
            booked = (p.get('email') or '').strip().lower()
            mailed = ALIASES.get(booked, booked)
            if not mailed:
                continue
            leads = http('POST', 'https://api.instantly.ai/api/v2/leads/list',
                         ins, {'search': mailed, 'limit': 5}).get('items') or []
            lead = next((x for x in leads
                         if (x.get('email') or '').lower() == mailed), None)
            if lead:
                hit = (p, booked, mailed, lead)
                break
        if not hit:
            continue

        p, booked, mailed, lead = hit
        if campaigns is None:
            cs = http('GET', 'https://api.instantly.ai/api/v2/campaigns?limit=100',
                      ins).get('items') or []
            campaigns = {x['id']: x['name'] for x in cs}
        pr = m['properties']
        name = ' '.join(x for x in (p.get('firstname'), p.get('lastname')) if x) \
            or booked
        biz = p.get('company') or lead.get('company_name') or ''
        lines = [
            ':calendar: *Meeting booked* by %s%s' % (name, (', ' + biz) if biz else ''),
            '*When:* %s' % when(ts(pr.get('hs_meeting_start_time'))),
            '*Email:* %s' % booked
            + ('  (we mailed %s)' % mailed if mailed != booked else ''),
            '*Campaign:* %s' % campaigns.get(lead.get('campaign'), lead.get('campaign')),
            '*Meeting:* %s' % (pr.get('hs_meeting_title') or 'untitled'),
        ]
        text = '\n'.join(lines)
        print(text, '\n')
        if dry:
            continue
        http('POST', env['SLACK_WEBHOOK_URL'], body={'text': text})
        seen.add(m['id'])
        posted += 1

    if not dry:
        state = {'seen': sorted(seen)[-2000:], 'last': now.isoformat()}
        json.dump(state, open(STATE, 'w', encoding='utf-8'))
    print('%s  meetings checked: %d  posted: %d%s' % (
        now.strftime('%Y-%m-%d %H:%M UTC'), len(meetings), posted,
        '  (dry run)' if dry else ''))


if __name__ == '__main__':
    main()
