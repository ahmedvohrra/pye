"""Check every lead in live Instantly campaigns carries the variables its copy uses (2026-11-30).

Read only. For each campaign, collects the {{Vars}} used in subjects and bodies,
pulls all leads, and flags any lead still due an email whose value is missing,
blank, a raw placeholder, ALL CAPS, junk-looking, or out of the expected set.

  python pipeline/check_variables.py           # writes build/var_check_issues.csv
"""
import collections
import csv
import json
import os
import re
import time

import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
API = 'https://api.instantly.ai/api/v2'
BUILTIN = {'sendingAccountFirstName', 'firstName', 'lastName', 'companyName', 'email'}
# lead status: 1 active, 2 paused, 3 completed, -1 bounced, -2 unsubscribed, -3 skipped
DONE = {3, -1, -2, -3}
POS_OK = re.compile(r'^(SpotOn|SkyTab|Shift4( Dine)?|Toast|Square|Clover|Lightspeed|Revel|Aloha|NCR Aloha|'
                    r'Harbortouch|POSitouch|Restaurant Manager|Future POS|Focus POS|HungerRush|Heartland|'
                    r'TouchBistro|Micros|Oracle Micros|Oracle Simphony|PAR Brink|Brink|Olo|ChowNow|'
                    r'OrderExperience|BentoBox|Owner\.com|MenuDrive|Popmenu|Slice|Upserve|Epos Now|Tevalis|'
                    r'Zonal|Kounta|iKentoo|Lavu|Rezku|Qu|Xenial|Breadcrumb|Talech|SpeedLine|Thrive|Menufy|'
                    r'Grubhub|DoorDash|Uber Eats|[A-Z][\w.&\' -]{1,30})$')


def key():
    return next(l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env'), encoding='utf-8')
                if l.startswith('INSTANTLY_API_KEY='))


def get(s, method, url, **kw):
    for i in range(5):
        try:
            r = s.request(method, url, timeout=90, **kw)
            if r.status_code == 429:
                time.sleep(5 * (i + 1))
                continue
            return r.json()
        except requests.RequestException:
            time.sleep(5 * (i + 1))
    raise SystemExit('Instantly API kept failing: ' + url)


def problems(var, val):
    v = (val or '').strip() if isinstance(val, str) else ('' if val is None else str(val))
    if var in ('NewLocation',):            # may legitimately be empty
        return [] if '{{' not in v else ['raw placeholder']
    if not v:
        return ['missing/blank']
    out = []
    if '{{' in v or '}}' in v:
        out.append('raw placeholder')
    if re.search(r'\bnan\b|\bnone\b|\bnull\b|undefined|#N/A', v, re.I):
        out.append('junk value')
    if len(v) > 4 and v.isupper() and var != 'POS':
        out.append('ALL CAPS')
    if var == 'Greet' and (len(v.split()) > 2 or not re.match(r"^[A-Z][a-zA-Z'\-]+( [A-Z][a-zA-Z'\-]+)?$", v)):
        out.append('greet not a clean first name')
    if var == 'Greet' and v.lower() in ('there', 'team', 'info', 'admin', 'owner', 'manager', 'hello'):
        out.append('greet is generic word')
    if var == 'Restaurant':
        if re.search(r'\b(llc|inc|corp|ltd|l\.l\.c)\b\.?', v, re.I):
            out.append('legal suffix in name')
        if re.search(r'https?://|www\.|\.com\b', v, re.I):
            out.append('url in name')
        if len(v) > 45:
            out.append('name too long')
        if v != v.strip() or '  ' in v:
            out.append('extra spaces')
    if var == 'POS' and not POS_OK.match(v):
        out.append('unexpected POS value')
    if var == 'Article' and v not in ('a', 'an', 'A', 'An', 'another', 'your'):
        out.append('odd article')
    if var == 'Where' and not re.match(r'^(across|in|with|at|from)\b', v):
        out.append('where phrasing')
    if var == 'Proof' and not v.endswith('.'):
        out.append('proof missing full stop')
    return out


def main():
    s = requests.Session()
    s.headers['Authorization'] = 'Bearer ' + key()
    camps = get(s, 'GET', API + '/campaigns', params={'limit': 100})['items']
    rows, summary = [], []
    for c in camps:
        if c['status'] not in (1, 2):      # only active or paused (will resume)
            continue
        used = set()
        for st in (c.get('sequences') or [{}])[0].get('steps', []):
            for v in st['variants']:
                used |= set(re.findall(r'\{\{\s*([^}]+?)\s*\}\}', (v.get('subject') or '') + v.get('body', '')))
        need = sorted(used - BUILTIN)
        leads, after = [], None
        while True:
            body = {'campaign': c['id'], 'limit': 100}
            if after:
                body['starting_after'] = after
            d = get(s, 'POST', API + '/leads/list', json=body)
            leads += d.get('items', [])
            after = d.get('next_starting_after')
            if not after or not d.get('items'):
                break
        due = [l for l in leads if l.get('status') not in DONE]
        bad = collections.Counter()
        vals = collections.defaultdict(collections.Counter)
        for l in due:
            p = l.get('payload') or {}
            for var in need:
                val = p.get(var)
                vals[var][str(val)[:40]] += 1
                for pr in problems(var, val):
                    bad[(var, pr)] += 1
                    rows.append({'campaign': c['name'], 'email': l.get('email'), 'lead_status': l.get('status'),
                                 'variable': var, 'value': '' if val is None else str(val), 'problem': pr})
        summary.append((c['name'], len(leads), len(due), need, bad, vals))
        print('%-32s leads %4d  still due %4d  vars %s' % (c['name'], len(leads), len(due), need), flush=True)
        for (var, pr), n in bad.most_common():
            print('      %-12s %-30s %d' % (var, pr, n), flush=True)
    with open(os.path.join(ROOT, 'build', 'var_check_issues.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['campaign', 'email', 'lead_status', 'variable', 'value', 'problem'])
        w.writeheader()
        w.writerows(rows)
    json.dump({n: {'leads': a, 'due': b, 'vars': v, 'top_values': {k: x.most_common(12) for k, x in vals.items()}}
               for n, a, b, v, _, vals in summary},
              open(os.path.join(ROOT, 'build', 'var_check_values.json'), 'w', encoding='utf-8'), indent=1)
    print('issues: %d rows -> build/var_check_issues.csv' % len(rows))


if __name__ == '__main__':
    main()
