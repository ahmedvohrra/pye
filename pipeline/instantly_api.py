"""Thin wrapper over the Instantly v2 API.

Cloudflare rejects a plain urllib request from this machine (403, error 1010),
so every call goes through requests with a browser User-Agent.

The API key lives in .env as INSTANTLY_API_KEY and is never printed.

  from instantly_api import api
  api('GET', '/api/v2/accounts', params={'limit': 100})
"""
import json, os

import requests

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


def api(method, path, body=None, params=None, timeout=60):
    # HEADERS always declares application/json, and Instantly rejects a
    # DELETE that says so and then sends nothing:
    #   FST_ERR_CTP_EMPTY_JSON_BODY, "Body cannot be empty"
    # It comes back as a 400, which this function returns as a dict rather
    # than raising, so a caller that does not inspect the result reads a
    # failed delete as a successful one. That happened on 2026-10-13: a lead
    # was reported removed twice and was still in the campaign both times.
    # An empty object satisfies the content-type and changes nothing else.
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
