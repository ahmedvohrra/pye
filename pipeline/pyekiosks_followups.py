"""Send the pending Step 2 and Step 3 to leads whose thread started on pyekiosks.com (2026-11-30).

pyekiosks.com is SURBL-listed, so its 3 mailboxes were pulled from every
campaign. 115 leads got Step 1 from one of them and then stalled. Ahmed
(2026-11-30): send them the same Step 2 and Step 3 they were due, from the
same mailbox, and never let pyekiosks start a new lead.

Instantly can't restrict a mailbox to follow-ups, so each (source campaign,
mailbox) pair gets its own small campaign holding only those leads:
  step 1 = the source campaign's live Step 2, subject "Re: <the subject they got>"
  step 2 = the source campaign's live Step 3, same thread
Leads are MOVED (not copied) so the source campaign can't also mail them.

  python pipeline/pyekiosks_followups.py plan      # print what would be built
  python pipeline/pyekiosks_followups.py build     # create campaigns (paused), move leads, read back
  python pipeline/pyekiosks_followups.py activate  # activate after Ahmed's OK
"""
import copy
import json
import os
import sys
import time

import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
API = 'https://api.instantly.ai/api/v2'
STATE = os.path.join(ROOT, 'build', 'pyekiosks_followups_state.json')
SHORT = {'Pye SO-spoton-skytab no-name': 'SO', 'Pye H-multi-location no-name': 'H', 'Pye E-pos no-name': 'E',
         'Pye UK-multi-site': 'UK', 'Pye CA-A-multi-store': 'CA-A', 'Pye CA-B-pos': 'CA-B', 'Pye CA-C-shift4': 'CA-C'}
DAILY = 10


def session():
    k = next(l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env'), encoding='utf-8')
             if l.startswith('INSTANTLY_API_KEY='))
    s = requests.Session()
    s.headers['Authorization'] = 'Bearer ' + k
    return s


def call(s, method, path, **kw):
    for t in range(10):
        try:
            r = s.request(method, API + path, timeout=90, **kw)
            if r.status_code == 429:
                time.sleep(5 * (t + 1))
                continue
            return r
        except requests.RequestException:
            time.sleep(10)
    raise SystemExit('Instantly unreachable: ' + path)


def groups():
    det = json.load(open(os.path.join(ROOT, 'build', 'pyekiosks_followups_detail.json')))
    g = {}
    for d in det:
        if d['last_step'] != '1' or d.get('replied'):
            continue                      # only leads that got Step 1 and nothing since
        g.setdefault((d['campaign'], d['last_from']), []).append(d)
    return g


def build_campaign(src, mailbox, name):
    st = src['sequences'][0]['steps']
    s2, s3 = copy.deepcopy(st[1]), copy.deepcopy(st[2])
    for v in s2['variants']:
        v['subject'] = 'Re: {{OrigSubject}}'
    for v in s3['variants']:
        v['subject'] = ''
    s2['delay'], s3['delay'] = st[1].get('delay', 4), st[2].get('delay', 7)   # Step 2 -> 3 gap stays as in source
    return {'name': name, 'campaign_schedule': src['campaign_schedule'], 'email_list': [mailbox],
            'daily_limit': DAILY, 'stop_on_reply': True, 'text_only': src.get('text_only', True),
            'open_tracking': False, 'sequences': [{'steps': [s2, s3]}]}


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'plan'
    s = session()
    src = json.load(open(os.path.join(ROOT, 'build', 'pyekiosks_source_campaigns.json')))
    g = groups()
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    for (camp, mbox), leads in sorted(g.items()):
        name = 'Pye FU-pyekiosks %s %s' % (SHORT[camp], mbox.split('@')[0])
        if os.environ.get('ONLY') and os.environ['ONLY'] != name:
            continue
        print('%-40s %2d leads' % (name, len(leads)), flush=True)
        if mode == 'plan':
            continue
        if mode == 'build':
            st = state.get(name) or {}
            if not st.get('id'):
                body = build_campaign(src[camp], mbox, name)
                r = call(s, 'POST', '/campaigns', json=body)
                if r.status_code not in (200, 201):
                    raise SystemExit('create failed %s: %s' % (name, r.text[:300]))
                st = {'id': r.json()['id'], 'moved': []}
                state[name] = st
                json.dump(state, open(STATE, 'w'), indent=1)
            todo = [d for d in leads if d['email'] not in st['moved']]
            ids, emails = [], []
            already = {x['email'].lower() for x in call(s, 'POST', '/leads/list', json={
                'campaign': st['id'], 'limit': 100}).json().get('items', [])}
            for d in todo:
                if d['email'].lower() in already:
                    emails.append(d['email'])
                    continue
                items = call(s, 'POST', '/leads/list', json={'campaign': src[camp]['id'], 'search': d['email'],
                                                            'limit': 5}).json().get('items', [])
                lead = next((x for x in items if x['email'].lower() == d['email'].lower()), None)
                if not lead:
                    print('   not found in source:', d['email'])
                    continue
                ids.append(lead['id'])
                emails.append(d['email'])
            if ids:
                # one move job per group; Instantly allows one job per source campaign at a time
                for attempt in range(30):
                    r = call(s, 'POST', '/leads/move', json={'ids': ids, 'campaign': src[camp]['id'],
                                                             'to_campaign_id': st['id']})
                    if r.status_code != 409:
                        break
                    time.sleep(20)
                if r.status_code not in (200, 201, 202):
                    print('   move failed', r.status_code, r.text[:200])
                    emails = [e for e in emails if e.lower() in already]
            st['moved'] = sorted(set(st['moved']) | set(emails))
            json.dump(state, open(STATE, 'w'), indent=1)
            # The move is a background job and may hand the lead a new id, so set
            # OrigSubject only once the lead shows up in the new campaign.
            subj = {d['email'].lower(): d['orig_subject'] for d in leads}
            for attempt in range(8):
                got = call(s, 'POST', '/leads/list', json={'campaign': st['id'], 'limit': 100}).json().get('items', [])
                missing = [x for x in got if not (x.get('payload') or {}).get('OrigSubject')]
                for x in missing:
                    pay = dict(x.get('payload') or {})
                    pay['OrigSubject'] = subj.get(x['email'].lower(), '')
                    call(s, 'PATCH', '/leads/' + x['id'], json={'custom_variables': pay})
                if len(got) >= len(st['moved']) and not missing:
                    break
                time.sleep(10)
        if mode in ('build', 'check'):
            st = state[name]
            time.sleep(3)
            got = call(s, 'POST', '/leads/list', json={'campaign': st['id'], 'limit': 100}).json().get('items', [])
            ok = sum(1 for x in got if (x.get('payload') or {}).get('OrigSubject'))
            print('   read back: %d leads in campaign, %d with OrigSubject' % (len(got), ok), flush=True)
        if mode == 'activate':
            r = call(s, 'POST', '/campaigns/%s/activate' % state[name]['id'], json={})
            print('   activate', r.status_code)


if __name__ == '__main__':
    main()
