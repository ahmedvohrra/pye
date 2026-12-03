"""Check that each lead still holds the job we think they hold (2026-12-02).

Jègil found a lead (Church's CIO) whose LinkedIn role ended in March 2026 while
our data still showed him there. Email verification cannot catch this: the
mailbox stays open after people leave.

Reads LinkedIn work history through Apify harvestapi~linkedin-profile-scraper
("Profile details no email", $0.004/profile, price read live 2026-12-02). No
login, no email search, phones dropped. Status per lead:
  current      - a role at the lead's company has no end date ("Present")
  left         - roles at that company exist, all have end dates
  not found    - profile read, company not in the work history
  no profile   - no LinkedIn URL or the scrape returned nothing

  python pipeline/linkedin_job_check.py leads.csv urls.json -o out.csv --cap 1.10
"""
import argparse, csv, json, os, re, time
import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ACTOR = 'harvestapi~linkedin-profile-scraper'


def token():
    return next(l.split('=', 1)[1].strip() for l in open(os.path.join(ROOT, '.env'), encoding='utf-8')
                if l.startswith('APIFY_TOKEN='))


def slug(u):
    m = re.search(r'linkedin\.com/in/([^/?#]+)', u or '')
    return m.group(1).lower().rstrip('/') if m else ''


def norm(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower().replace('&', 'and'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('leads'); ap.add_argument('urls'); ap.add_argument('-o', '--out', required=True)
    ap.add_argument('--cap', type=float, default=1.10)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.leads, encoding='utf-8')))
    li = json.load(open(a.urls, encoding='utf-8'))
    urls = sorted({li[r['Email'].lower()] for r in rows if li.get(r['Email'].lower())})
    raw = a.out.replace('.csv', '_raw.json')
    if os.path.exists(raw):
        items = json.load(open(raw, encoding='utf-8'))
    else:
        h = {'Authorization': 'Bearer ' + token()}
        run = requests.post('https://api.apify.com/v2/acts/%s/runs' % ACTOR, headers=h, timeout=60,
                            params={'maxTotalChargeUsd': a.cap},
                            json={'profileScraperMode': 'Profile details no email ($4 per 1k)', 'urls': urls}).json()
        if 'error' in run:
            raise SystemExit(run['error'])
        rid = run['data']['id']
        while True:
            time.sleep(15)
            s = requests.get('https://api.apify.com/v2/actor-runs/' + rid, headers=h, timeout=30).json()['data']
            if s['status'] not in ('READY', 'RUNNING'):
                break
        items = requests.get('https://api.apify.com/v2/datasets/%s/items' % s['defaultDatasetId'],
                             params={'clean': 1, 'limit': 5000}, headers=h, timeout=120).json()
        for x in items:
            for k in list(x):
                if any(w in k.lower() for w in ('phone', 'email', 'mobile')):
                    x.pop(k)
        json.dump(items, open(raw, 'w', encoding='utf-8'))
        print('run %s, %d profiles, $%.3f' % (s['status'], len(items), s.get('usageTotalUsd') or 0))
    by = {}
    for x in items:
        for key in (x.get('publicIdentifier'), slug(x.get('linkedinUrl') or x.get('url') or '')):
            if key:
                by[key.lower()] = x
    byname = {}
    for x in items:
        byname.setdefault((norm(x.get('firstName')), norm(x.get('lastName'))), x)
    out = []
    for r in rows:
        u = li.get(r['Email'].lower(), '')
        from urllib.parse import unquote
        p = by.get(slug(u)) or by.get(unquote(slug(u))) or (byname.get((norm(r['First']), norm(r['Last']))) if u else None)
        status, detail = 'no profile', ''
        if p:
            exps = p.get('experience') or []
            comp, dom = norm(r['Company']), norm(r['Website'].split('.')[0])
            hits = [e for e in exps if comp[:6] and (comp[:6] in norm(e.get('companyName')) or dom[:6] in norm(e.get('companyName')) or norm(e.get('companyName'))[:6] in comp)]
            if not hits:
                status = 'not found'
                cur = [e for e in exps if not (e.get('endDate') or {}).get('text') or 'present' in str(e.get('endDate')).lower()]
                detail = 'now: ' + '; '.join('%s at %s' % (e.get('position'), e.get('companyName')) for e in cur[:2])
            else:
                live = [e for e in hits if 'present' in json.dumps(e.get('endDate') or 'present').lower()]
                if live:
                    status, detail = 'current', live[0].get('position') or ''
                else:
                    e = hits[0]
                    status = 'left'
                    cur = [x2 for x2 in exps if 'present' in json.dumps(x2.get('endDate') or 'present').lower()]
                    detail = 'ended %s; now: %s' % ((e.get('endDate') or {}).get('text', ''), '; '.join('%s at %s' % (c.get('position'), c.get('companyName')) for c in cur[:2]) or 'no current job listed')
        out.append({'email': r['Email'], 'linkedin': u, 'job_status': status, 'detail': detail[:200]})
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    import collections
    print(collections.Counter(o['job_status'] for o in out), '->', a.out)


if __name__ == '__main__':
    main()
