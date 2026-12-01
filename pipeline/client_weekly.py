"""Facts for the weekly update to Jègil (Ahmed, 2026-11-25).

Prints the numbers and the pipeline that the Tuesday routine turns into a
short, simple-English update. The routine emails the draft to Ahmed only;
Ahmed forwards it to Jègil himself.

Sources:
  runway_report.funnel()        this week vs last: reached, sent, replies, interested
  data/interested.csv           interested leads and the next step
  build/followups-sent.log      what we sent each interested lead, and when
  runway_report.blacklist()     sending-domain blacklist check

  python pipeline/client_weekly.py            # prints JSON facts
"""
import csv
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import runway_report as R                                   # noqa: E402

LOG = os.path.join(ROOT, 'build', 'followups-sent.log')


def last_sends(days=7):
    since = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(days=days)
    out = {}
    if not os.path.exists(LOG):
        return out
    for line in open(LOG, encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if len(p) < 4 or p[2] != 'SENT':
            continue
        try:
            t = dt.datetime.fromisoformat(p[0])
        except ValueError:
            continue
        if t >= since and 'test' not in p[1]:
            out[p[3].lower()] = {'key': p[1], 'when': p[0][:10]}
    return out


def main():
    today = dt.date.today()
    fun = R.funnel(today)
    sent = last_sends()
    pipe = []
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'interested.csv'), encoding='utf-8')):
        s = sent.get(r['email'].lower())
        pipe.append({'business': r['business'], 'contact': r.get('contact', ''),
                     'next_step': r.get('next_step', ''),
                     'we_sent_this_week': ('%s on %s' % (s['key'], s['when'])) if s else ''})
    others = [{'to': e, 'what': v['key'], 'when': v['when']} for e, v in sent.items()
              if e not in {r['email'].lower() for r in csv.DictReader(
                  open(os.path.join(ROOT, 'data', 'interested.csv'), encoding='utf-8'))}]
    print(json.dumps({'date': today.isoformat(), 'weeks': fun, 'pipeline': pipe,
                      'other_followups_this_week': others,
                      'blacklist': R.blacklist()}, indent=1, default=str))


if __name__ == '__main__':
    main()
