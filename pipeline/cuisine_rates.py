"""Reply and interest rate by cuisine (Ahmed, 2026-11-25).

Reads every lead in Instantly once (company name, reply count, interest
status, whether it was contacted), guesses a cuisine from the business name
with keyword rules, and prints contacted / replied / interested per cuisine.
Names that match no rule go to "other". Keyword guesses, so read small
groups with care.

  python pipeline/cuisine_rates.py
"""
import collections
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api                               # noqa: E402

RULES = [
    ('coffee/donut', r"dunkin|coffee|espresso|donut|doughnut|krispy|tim horton|caf[eé]\b|cafe|roaster|scooter"),
    ('ice cream/dessert', r"baskin|cold stone|ice cream|gelato|froyo|yogurt|dessert|bakery|cookie|crumbl|cupcake|nothing bundt|cinnabon|pastry|creamery|dairy queen"),
    ('juice/smoothie/tea', r"juice|smoothie|boba|bubble tea|\btea\b|tropical smoothie|jamba|kung fu|acai|playa bowl"),
    ('pizza', r"pizz|papa john|domino|little caesar|marco'?s|hungry howie"),
    ('burger', r"burger|five guys|smashburger|whataburger|culver|wendy|checkers|rally|habit\b"),
    ('chicken/wings', r"chicken|wing|popeye|chick|zaxby|raising cane|bojangle|church'?s|hot chicken"),
    ('mexican', r"taco|burrito|mexican|taqueria|chipotle|qdoba|moe'?s|cantina|tex.?mex|del taco|el pollo"),
    ('mediterranean/greek', r"gyro|falafel|mediterr|greek|kabob|kebab|shawarma|halal|pita|cava\b|hummus"),
    ('asian', r"thai|sushi|ramen|pho|wok|china|chinese|asian|teriyaki|poke|hibachi|korean|bbq chicken|panda|noodle|dumpling|banh|vietnam|indian|curry"),
    ('sandwich/deli/bagel', r"sub\b|subs\b|subway|jersey mike|jimmy john|firehouse|deli|sandwich|bagel|hoagie|potbelly|which wich"),
    ('breakfast/brunch', r"breakfast|brunch|pancake|biscuit|waffle|egg|first watch|ihop"),
    ('bbq/steak/grill', r"bbq|barbecue|smokehouse|steak|grill|rib"),
    ('salad/healthy', r"salad|bowl|fresh|green|vegan|healthy|sweetgreen"),
    ('bar/pub', r"\bbar\b|pub|tavern|brew|taproom|saloon|daq"),
]
RX = [(k, re.compile(p, re.I)) for k, p in RULES]


def cuisine(name):
    for k, rx in RX:
        if rx.search(name or ''):
            return k
    return 'other'


def all_leads():
    out, after = [], None
    while True:
        body = {'limit': 100}
        if after:
            body['starting_after'] = after
        for attempt in range(5):                       # Instantly's API times out now and then
            try:
                r = api('POST', '/api/v2/leads/list', body)
                break
            except Exception:
                if attempt == 4:
                    raise
                import time
                time.sleep(20 * (attempt + 1))
        items = r.get('items', []) if isinstance(r, dict) else []
        out += items
        after = r.get('next_starting_after') if isinstance(r, dict) else None
        if not items or not after:
            return out


def main():
    leads = all_leads()
    agg = collections.defaultdict(lambda: [0, 0, 0])
    rows = []
    for l in leads:
        if not l.get('timestamp_last_contact'):
            continue                                   # never emailed
        name = l.get('company_name') or (l.get('payload') or {}).get('Restaurant') or ''
        c = cuisine(name)
        replied = (l.get('email_reply_count') or 0) > 0
        interested = (l.get('lt_interest_status') or 0) == 1
        a = agg[c]
        a[0] += 1
        a[1] += replied
        a[2] += interested
        rows.append({'email': l.get('email'), 'company': name, 'cuisine': c,
                     'replied': int(replied), 'interested': int(interested)})
    print('%-22s %9s %8s %6s %11s' % ('cuisine', 'contacted', 'replied', 'rate', 'interested'))
    for c, (n, r, i) in sorted(agg.items(), key=lambda x: -x[1][0]):
        print('%-22s %9d %8d %5.1f%% %11d' % (c, n, r, 100.0 * r / n if n else 0, i))
    tot = [sum(v[j] for v in agg.values()) for j in range(3)]
    print('%-22s %9d %8d %5.1f%% %11d' % ('TOTAL', tot[0], tot[1], 100.0 * tot[1] / max(tot[0], 1), tot[2]))
    path = os.path.join(HERE, '..', 'build', 'cuisine_rates.csv')
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print('rows ->', path)


if __name__ == '__main__':
    main()
