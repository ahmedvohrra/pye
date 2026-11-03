"""Does each send-ready address sit on a domain that can receive mail?

This is not verification: a live domain can still hold a dead mailbox. That is
MillionVerifier's job. What this catches for free is the domain that cannot
receive anything at all, which is the most damaging bounce during warmup.

Retries matter. An earlier run reported 44% live because the resolver was rate-
limiting, not because the domains were dead. A domain is only called dead after
two resolvers both say NXDOMAIN or no MX and no A record.

  python check_mx.py <csv> -o ../data/mx/mx_status.csv
"""
import argparse, csv, time, collections
import dns.resolver

RES = []
for ns in (['8.8.8.8', '8.8.4.4'], ['1.1.1.1', '1.0.0.1']):
    r = dns.resolver.Resolver(configure=False)
    r.nameservers = ns
    r.timeout, r.lifetime = 4, 8
    RES.append(r)


def status(dom):
    verdicts = []
    for res in RES:
        for attempt in range(3):
            try:
                ans = res.resolve(dom, 'MX')
                return 'live' if len(ans) else 'no mx'
            except dns.resolver.NXDOMAIN:
                verdicts.append('dead'); break
            except dns.resolver.NoAnswer:
                try:
                    res.resolve(dom, 'A')
                    return 'live (A only)'
                except Exception:
                    verdicts.append('no mx'); break
            except Exception:
                time.sleep(1 + attempt)
        else:
            verdicts.append('unknown')
    if verdicts and all(v == 'dead' for v in verdicts):
        return 'dead'
    if verdicts and all(v in ('dead', 'no mx') for v in verdicts):
        return 'no mx'
    return 'unknown'


ap = argparse.ArgumentParser()
ap.add_argument('infile')
ap.add_argument('-o', '--out', required=True)
a = ap.parse_args()
rows = [r for r in csv.DictReader(open(a.infile, encoding='utf-8-sig'))
        if r.get('icp_verdict', '').startswith('pass')]
doms = sorted({r['domain'].lower() for r in rows if r.get('domain')})
out = []
for d in doms:
    out.append({'domain': d, 'mx_status': status(d)})
with open(a.out, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=['domain', 'mx_status'])
    w.writeheader(); w.writerows(out)

# The FDD text wraps long lines, so an address at the end of a line can lose its
# last letter: patrick.sevy@cafebonappetit.co is cafebonappetit.com. Only repair
# when the short domain is dead AND the .com one actually receives mail.
repairs = []
for x in out:
    d = x['domain']
    if x['mx_status'] in ('dead', 'no mx') and d.endswith('.co'):
        if status(d + 'm').startswith('live'):
            repairs.append({'bad_domain': d, 'good_domain': d + 'm',
                            'evidence': '%s %s, %sm live' % (d, x['mx_status'], d)})
rp = a.out.replace('mx_status.csv', 'repairs.csv')
with open(rp, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=['bad_domain', 'good_domain', 'evidence'])
    w.writeheader(); w.writerows(repairs)
print('%d truncated domains repairable -> %s' % (len(repairs), rp))
c = collections.Counter(x['mx_status'] for x in out)
print('%d domains: %s' % (len(out), c.most_common()))
for x in out:
    if x['mx_status'] in ('dead', 'no mx'):
        print('  ', x['mx_status'], x['domain'])
