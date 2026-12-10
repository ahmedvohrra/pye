"""Thin wrapper over the Instantly v2 API.

Cloudflare rejects a plain urllib request from this machine (403, error 1010),
so every call goes through requests with a browser User-Agent.

The API key lives in .env as INSTANTLY_API_KEY and is never printed.

  from instantly_api import api
  api('GET', '/api/v2/accounts', params={'limit': 100})
"""
import json, os

import requests
import socket
import urllib3.util.connection

# IPv6 is broken on Ahmed's connection: calls hung or failed with WinError 10051
# (runway_report died on it 2026-12-09). Force IPv4.
urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BASE = 'https://api.instantly.ai'


def _key():
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        if line.startswith('INSTANTLY_API_KEY='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('INSTANTLY_API_KEY missing from .env')


HEADERS = {
    'Authorization': 'Bearer ' + _key(),
    'Accept': 'application/json',
    'Content-Type': 'application/json',
    'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/124.0 Safari/537.36'),
}



# ---------------------------------------------------------------------------
# Catch-all guard (Ahmed, 2026-12-02).
#
# On 1 Dec the Exa batch put five guessed addresses on catch-all domains into
# H-multi-location named and three of them bounced (11% for the campaign).
# The main pipeline already holds catch-all rows (build_master.py, since
# 14 Oct), but side uploaders went straight to the API and skipped that hold.
# So the block lives here, where every upload passes: any address that
# MillionVerifier called catch_all (or invalid) in any of our verified files
# is dropped from POST /api/v2/leads and /api/v2/leads/add, unless it is
# listed in data/catch_all_released.csv. The call returns a 409-style error
# for a single lead; for a bulk add the blocked rows are removed and printed.
# ---------------------------------------------------------------------------
_VERDICTS = None
BLOCK_RESULTS = {'catch_all', 'invalid'}


def _verdicts():
    global _VERDICTS
    if _VERDICTS is not None:
        return _VERDICTS
    import csv, glob
    v, released = {}, set()
    files = [os.path.join(ROOT, 'data', 'verified.csv')] + sorted(
        glob.glob(os.path.join(ROOT, 'build', '*verified*.csv')))
    for f in files:
        try:
            for r in csv.DictReader(open(f, encoding='utf-8')):
                e = (r.get('email') or '').strip().lower()
                res = (r.get('result') or r.get('mv_result') or '').strip().lower()
                if e and res:
                    # a later "ok" for the same address wins over an older verdict
                    if res == 'ok' or e not in v:
                        v[e] = res
        except (OSError, csv.Error):
            continue
    try:
        for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'catch_all_released.csv'), encoding='utf-8')):
            e = (r.get('email') or '').strip().lower()
            if e:
                released.add(e)
    except OSError:
        pass
    _VERDICTS = (v, released)
    return _VERDICTS


def blocked_reason(email):
    """'catch_all' / 'invalid' if this address must not be uploaded, else ''."""
    v, released = _verdicts()
    e = (email or '').strip().lower()
    res = v.get(e, '')
    if res in BLOCK_RESULTS and not (res == 'catch_all' and e in released):
        return res
    return ''


def _guard_upload(method, path, body):
    """Strip blocked addresses from a lead upload. Returns (body, error_or_None)."""
    if method.upper() != 'POST' or not isinstance(body, dict):
        return body, None
    p = path.rstrip('/')
    if p == '/api/v2/leads':
        why = blocked_reason(body.get('email'))
        if why:
            print('BLOCKED upload of %s: MillionVerifier %s' % (body.get('email'), why))
            return body, {'_status': 409, '_error': {'message': 'blocked: %s (MillionVerifier)' % why,
                                                      'email': body.get('email')}}
    elif p == '/api/v2/leads/add' and isinstance(body.get('leads'), list):
        keep, drop = [], []
        for l in body['leads']:
            (drop if blocked_reason((l or {}).get('email')) else keep).append(l)
        for l in drop:
            print('BLOCKED upload of %s: MillionVerifier %s' % (l.get('email'), blocked_reason(l.get('email'))))
        if drop:
            body = dict(body, leads=keep)
        if not keep:
            return body, {'_status': 409, '_error': {'message': 'blocked: every lead is catch_all/invalid'}}
    return body, None

# pyekiosks.com is SURBL-listed (2026-11-22). Its 3 mailboxes may only send
# follow-ups to threads they already started, from the 'Pye FU-pyekiosks ...'
# campaigns (one mailbox each, leads moved in by hand). Ahmed, 2026-12-07:
# never let them start a new lead. D-opening named still listed them and
# started 3 new threads on 1 Dec, a day after the 30 Nov clean-up.
def _guard_pyekiosks(method, path, body):
    if method.upper() not in ('POST', 'PATCH') or not isinstance(body, dict):
        return None
    if not path.startswith('/api/v2/campaigns'):
        return None
    pk = [e for e in body.get('email_list') or [] if str(e).lower().endswith('@pyekiosks.com')]
    if pk and not str(body.get('name') or '').startswith('Pye FU-pyekiosks'):
        print('BLOCKED: %s may only be in a Pye FU-pyekiosks campaign' % ', '.join(pk))
        return {'_status': 409, '_error': {'message': 'blocked: pyekiosks.com mailboxes only in Pye FU-pyekiosks campaigns'}}
    return None


def api(method, path, body=None, params=None, timeout=60):
    # HEADERS always declares application/json, and Instantly rejects a
    # DELETE that says so and then sends nothing:
    #   FST_ERR_CTP_EMPTY_JSON_BODY, "Body cannot be empty"
    # It comes back as a 400, which this function returns as a dict rather
    # than raising, so a caller that does not inspect the result reads a
    # failed delete as a successful one. That happened on 2026-10-13: a lead
    # was reported removed twice and was still in the campaign both times.
    # An empty object satisfies the content-type and changes nothing else.
    body, blocked = _guard_upload(method, path, body)
    blocked = blocked or _guard_pyekiosks(method, path, body)
    if blocked:
        return blocked
    if body is None and method.upper() == 'DELETE':
        body = {}
    r = requests.request(method, BASE + path, headers=HEADERS,
                         data=json.dumps(body) if body is not None else None,
                         params=params, timeout=timeout)
    try:
        data = r.json()
    except ValueError:
        data = {'raw': r.text[:400]}
    if r.status_code >= 400:
        return {'_status': r.status_code, '_error': data}
    return data


def paged(path, params=None, key='items'):
    """Every page of a list endpoint."""
    out, params = [], dict(params or {})
    params.setdefault('limit', 100)
    while True:
        r = api('GET', path, params=params)
        if '_error' in r:
            # Returning the error dict let callers do len() on it and get the
            # number of KEYS: a dead GET against the POST-only /leads/list read
            # back as "2 leads per campaign" on 2026-10-09, which is exactly the
            # shape of a real answer and so was believed. Fail loudly instead.
            raise RuntimeError('%s %s -> %s %s'
                               % ('GET', path, r['_status'], r['_error']))
        out += r.get(key, [])
        nxt = r.get('next_starting_after')
        if not nxt:
            return out
        params['starting_after'] = nxt
