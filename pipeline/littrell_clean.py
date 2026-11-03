"""Clean all of Littrell's contacts (batch 1, batch 2, Brizo) with one rule set.

History (2026-09-16). Batch 1 was filtered only for freshness and restaurants,
with no script. Checking it against these rules showed two things:

  - batch 1 kept people who do not work at the restaurant. Brizo sometimes
    attaches a venue to someone at a supplier or an unrelated company:
    jawad@uber.com for Ippudo, mark.contreras@sysco.com for Chubby's Diner,
    plus Grubhub, Santander and Gap addresses. Those are dropped now.
  - a first strict version of these rules threw out real restaurants
    ("Home Run Inn" is a pizza chain, "Center Court Pizza & Brew") and real
    group domains (gnpizza.com, tcgdine.com, meninhospitality.com), and
    dropped CFOs and purchasing managers, who do take part in an equipment
    decision. The rules below are the corrected version.

Rules:
  - Last Seen 2025 or later, US, has an email
  - restaurant: a name with a food word is a restaurant even if it also says
    Inn, Brewing or Distillery; without one, hotels, resorts, breweries,
    beverage makers, cinemas, golf and the like are dropped
  - role: HR/recruiting, marketing/brand/PR, sales/business development,
    legal and IT are dropped; finance and purchasing stay
  - the address must belong to the business: known supplier/corporate domains
    are always dropped; otherwise the domain must match the name, or be shared
    by 2+ contacts at the same company, or look like a hospitality group
  - Brizo sheet: rows Littrell highlighted yellow are his trash

Output:  data/littrell/littrell_contacts_all.csv  (all three sources)
         data/littrell/littrell_dropped.csv       (every dropped row + reason)

  python littrell_clean.py
"""
import csv, os, re, sys, collections
import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from location_rules import _fuzzy, _label, FREEMAIL, _verified_owners

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'littrell', 'raw')
OUT = os.path.join(ROOT, 'data', 'littrell', 'littrell_contacts_all.csv')
DROP = os.path.join(ROOT, 'data', 'littrell', 'littrell_dropped.csv')

FOOD = re.compile(
    r'restaurant|pizz|grill|cafe|café|kitchen|taco|taquer|burger|bbq|'
    r'barbecue|diner|bistro|eatery|bakery|bagel|deli\b|sushi|ramen|noodle|'
    r'chicken|wings|steak|seafood|oyster|coffee|donut|doughnut|ice cream|'
    r'creamery|smokehouse|cantina|trattoria|osteria|tavern|pub\b|\bbar\b|'
    r'sandwich|sub\b|subs\b|bowl|poke|pho\b|food|breakfast|brunch', re.I)
NOT_RESTAURANT = re.compile(
    r'brew(ing|ery)?\b|distill|winery|vineyard|cellars|spirits|beverage|'
    r'anheuser|molson|coors|heineken|hotel|resort|casino|\binn\b|lodge|'
    r'country club|golf|hospital|university|college|school|stadium|arena|'
    r'airport|cinema|theat(er|re)|bowling|mechanical|culinaire|spa\b', re.I)
BACK_OFFICE = re.compile(
    r'human resources|\bhr\b|recruit|talent|payroll|marketing|\bbrand\b|'
    r'communications|public relations|\bpr\b|social media|\bsales\b|'
    r'business development|legal|counsel|\bit\b|technology|information', re.I)
NOT_THEIR_COMPANY = re.compile(
    r'(^|\.)(uber|sysco|usfoods|grubhub|doordash|toasttab|squareup|'
    r'santander|gapinc|restaurant365|staffpro|holidayseniorliving|'
    r'cardfoundry|allstate|anheuser-busch|pepsico|coca-cola|cocacola|'
    r'aramark|sodexo|compass-usa|marriott|hilton|hyatt|amazon|google|'
    r'microsoft|apple|oracle|salesforce|deloitte|pwc|kpmg|ey|jpmorgan|'
    r'chase|wellsfargo|bankofamerica|citi)\.[a-z.]+$', re.I)
GROUP_HINT = re.compile(r'dine|dining|hospitality|restaurant|group|homemade|'
                        r'eatery|kitchen|grill|pizza|taco|cafe|coffee|bakery|'
                        r'food|brands|concepts|hg$|bg$|rg$', re.I)
COLS = ['email', 'domain', 'website', 'first_name', 'last_name', 'title', 'dba',
        'company_name', 'city', 'state', 'phone', 'metro', 'address', 'source_sheet']


def rows_of(path, sheet=None, skip_yellow=False):
    wb = openpyxl.load_workbook(path)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    hdr = [c.value for c in ws[1]]
    for row in ws.iter_rows(min_row=2):
        vals = [c.value for c in row]
        if not any(vals):
            continue
        fill = row[0].fill
        rgb = fill.fgColor.rgb if fill is not None and fill.fill_type else None
        r = dict(zip(hdr, vals))
        yield r, ('marked yellow (trash) by Littrell' if skip_yellow and rgb == 'FFFFFF00' else '')


def company_of(r):
    return ' '.join(str(r.get(k) or '') for k in ('Company Name', 'Name (Establishment)')).strip()


def verdict(r, shared_domains):
    email = (r.get('Email') or '').strip().lower()
    if not email or '@' not in email:
        return 'no email'
    if str(r.get('Last Seen') or '')[:4] < '2025':
        return 'stale (last seen %s)' % str(r.get('Last Seen') or '?')[:10]
    if (r.get('Company Country') or 'US') != 'US':
        return 'not US'
    company = company_of(r)
    if NOT_RESTAURANT.search(company) and not FOOD.search(company):
        return 'not a restaurant: %s' % company[:40]
    if BACK_OFFICE.search(str(r.get('Title') or '')):
        return 'role unlikely to buy: %s' % str(r.get('Title'))[:40]
    dom = email.split('@')[1]
    if NOT_THEIR_COMPANY.search(dom):
        return 'address at another company: %s' % dom
    if dom not in FREEMAIL and dom not in _verified_owners():
        names = [r.get('Company Name'), r.get('Name (Establishment)')]
        label = _label('https://' + dom)
        ok = (any(_fuzzy(n, label) for n in names if n)
              or shared_domains.get((str(r.get('Company Name') or '').lower(), dom), 0) >= 2
              or GROUP_HINT.search(label))
        if not ok:
            return 'address at another company: %s' % dom
    return ''


def main():
    sources = [
        ('batch 1', list(rows_of(os.path.join(RAW, 'decision_maker_list.xlsx'), 'FIRST BATCH (2301 LEADS)'))),
        ('batch 2', list(rows_of(os.path.join(RAW, 'decision_maker_list.xlsx'), '2nd BATCH (1455 LEADS)'))),
        ('brizo', list(rows_of(os.path.join(RAW, 'brizo.xlsx'), skip_yellow=True))),
    ]
    shared = collections.Counter()
    for _, rows in sources:
        seen_pairs = set()
        for r, _ in rows:
            e = (r.get('Email') or '').strip().lower()
            if '@' in e:
                k = (str(r.get('Company Name') or '').lower(), e.split('@')[1])
                if (k, e) not in seen_pairs:
                    seen_pairs.add((k, e))
                    shared[k] += 1

    kept, dropped, seen = [], [], set()
    stats = collections.Counter()
    for label, rows in sources:
        for r, pre in rows:
            email = (r.get('Email') or '').strip().lower()
            why = pre or verdict(r, shared)
            if not why and email in seen:
                why = 'duplicate'
            if why:
                dropped.append({'source': label, 'email': email, 'company': r.get('Company Name'),
                                'title': r.get('Title'), 'reason': why})
                stats[(label, why.split(':')[0].split(' (')[0])] += 1
                continue
            seen.add(email)
            dom = email.split('@')[1]
            full = str(r.get('Full Name') or '').split()
            kept.append({
                'email': email, 'domain': dom,
                'website': '' if dom in FREEMAIL else 'https://' + dom,
                'first_name': full[0] if full else '',
                'last_name': ' '.join(full[1:]) if len(full) > 1 else '',
                'title': r.get('Title') or '',
                'dba': r.get('Name (Establishment)') or r.get('Company Name') or '',
                'company_name': r.get('Company Name') or '',
                'city': r.get('Company City') or '', 'state': r.get('Company State') or '',
                'phone': r.get('Phone') or '', 'metro': r.get('Company City') or '',
                'address': r.get('Full Address') or '', 'source_sheet': label})
            stats[(label, 'kept')] += 1

    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(kept)
    with open(DROP, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['source', 'email', 'company', 'title', 'reason'])
        w.writeheader()
        w.writerows(dropped)
    print('kept %d -> %s' % (len(kept), OUT))
    for (label, why), n in sorted(stats.items()):
        print('  %-8s %-30s %d' % (label, why, n))


if __name__ == '__main__':
    main()
