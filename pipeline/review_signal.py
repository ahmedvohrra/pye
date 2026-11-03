"""Read a restaurant's Google reviews and decide which complaint sequence fits.

This is the missing signal source for the review sequences. Without it those
sequences cannot be sent at all, because the opening line asserts something
about the reader's own reviews.

Why this reads review TEXT and not Google's topic chips
-------------------------------------------------------
Google publishes auto-clustered topic chips with counts, and they are tempting
because they are free. Measured on a real target store (Jersey Mike's, Eastern
Ave, Baltimore) the chips were: cheesesteak 16, chicken cheesesteak 4, veggie
sub 2, polite cashier 2, vegetarian options 2, glove use 5, food safety 3,
helpful staff 6, wait time 6, freshness 5.

Note what is missing. Google's own AI summary of that same store says "service
can be inconsistent", and a live review says "worst customer service from the
employees to the manager" -- but there is no negative-staff chip. The chips skew
positive and do not expose every complaint category. So chips are fine for
wait-time, useless for staff attitude, and we read the text instead.

The four categories, and why only four
--------------------------------------
A category earns a sequence only if a kiosk honestly fixes the thing complained
about. Four do:

    accuracy      guest picks the order themselves, kitchen sees their choice
    wait          a second ordering point, order taken without pulling staff
    online_wait   sharper case: the app queue is starving the counter
    staff         the ordering step stops depending on how the shift is going

Four do not, and are deliberately NOT scored:

    food safety / hygiene   a kiosk does not change glove use or food handling
    freshness / portions    kitchen and inventory problem, not an ordering one
    order cancellation      delivery-fulfilment problem; n=1 store when measured
    accountability          plausible, but one quote and no count behind it

Scoring is a SHARE of reviews read, never a raw count. A store with 3 wait
mentions in 500 reviews does not have a wait problem; the same 3 in 40 reviews
does. Measured spread on four stores was 0% to 4.6%, so a fixed count would have
been wrong on all four.

What stops a run costing more than it should
-------------------------------------------
Every one of these is here because the first version did not have it.

    maxCrawledPlacesPerSearch   the schema's default is no limit, so one
                                search term could return fifty billable
                                places, each with its own reviews
    maxReviews                  20, not 40: enough to score at a 3 per cent
                                share and half the bill
    a running total             the cap is re-checked before every row, not
                                once before the loop
    row-by-row writing          an interruption no longer throws away the
                                rows already paid for
    errors that are errors      a 403 used to come back as "no complaints"
    a name check                a review signal read off the wrong store
                                becomes a false sentence in a real email

    python review_signal.py in.csv --limit 3 --dry-run     # costs nothing
    python review_signal.py in.csv --limit 3 --yes --max-spend 0.10
    python review_signal.py in.csv --limit 100 --yes --max-spend 2.00         -o ../build/review-signal-100.csv
"""
import argparse
import csv
import collections
import os
import re
import sys
import time

import unicodedata

import requests

# Apify's Google Maps PLACES actor, not the reviews one.
#
# compass~google-maps-reviews-scraper was the obvious choice and is the wrong
# one: its input schema accepts startUrls and placeIds only. This script sends
# a name and a city, which that actor has no field for, so every call would
# have been ignored, fetch would have returned [] through its own except, and
# a full run would have reported "no restaurant has a wait problem" while
# still paying the per-run fee on every row. Read on 2026-10-28 from the live
# build's inputSchema, not from the README.
#
# crawler-google-places takes searchStringsArray, which is what we have, and
# returns the place with its reviews attached in one call.
ACTOR = os.environ.get('APIFY_PLACES_ACTOR', 'compass~crawler-google-places')
# Never used as a price. It is the ceiling a live lookup must come in under,
# so a misread of the API cannot quietly authorise a large run. The real price
# is read from Apify every time, because a constant in this file is exactly
# what turned $0.002 into $94.50 of job-scraper charges on 28 September.
MAX_SANE_PER_REVIEW = 0.01
MAX_SANE_PER_PLACE = 0.05
DEFAULT_MAX_SPEND = 5.0


class ApifyError(RuntimeError):
    pass


def prices(token):
    """(per review, per place, tier), read live. Never guessed.

    Per place is not one charge. Asking for reviews also triggers the
    'place-details-scraped' add-on, which the schema says plainly and which
    was missing from the first estimate, plus the per-run actor start. All
    three are summed here so the number quoted before a run is the number
    that actually lands on the bill.
    """
    me = requests.get('https://api.apify.com/v2/users/me?token=' + token,
                      timeout=60)
    me.raise_for_status()
    plan = (me.json().get('data', {}).get('plan') or {})
    # Apify maps paid plans onto pricing tiers; STARTER bills at BRONZE.
    tier = {'FREE': 'FREE', 'PERSONAL': 'BRONZE', 'STARTER': 'BRONZE',
            'SCALE': 'SILVER', 'BUSINESS': 'GOLD'}.get(
                (plan.get('id') or '').upper(), 'FREE')

    a = requests.get('https://api.apify.com/v2/acts/%s?token=%s'
                     % (ACTOR, token), timeout=60)
    a.raise_for_status()
    infos = a.json()['data'].get('pricingInfos') or []
    if not infos:
        raise ApifyError('%s publishes no pricing; refusing to run blind' % ACTOR)
    info = infos[-1]
    if info.get('pricingModel') != 'PAY_PER_EVENT':
        raise ApifyError('%s is now %s, not PAY_PER_EVENT. Re-check the cost '
                         'model before running.' % (ACTOR, info.get('pricingModel')))
    events = info['pricingPerEvent']['actorChargeEvents']

    def one(ev):
        t = ev.get('eventTieredPricingUsd')
        if t:
            return float(t[tier]['tieredEventPriceUsd'])
        return float(ev.get('eventPriceUsd') or 0)

    need = ('review-scraped', 'place-scraped', 'place-details-scraped',
            'apify-actor-start')
    missing = [k for k in need if k not in events]
    if missing:
        raise ApifyError('%s no longer charges for %s. Its pricing changed; '
                         're-read it before running.' % (ACTOR, missing))
    per_review = one(events['review-scraped'])
    # Everything billed once per row, whatever the row returns.
    per_place = (one(events['place-scraped'])
                 + one(events['place-details-scraped'])
                 + one(events['apify-actor-start']))

    if not per_review or per_review > MAX_SANE_PER_REVIEW:
        raise ApifyError('%s reports $%s per review, outside the sane range. '
                         'Refusing to run.' % (ACTOR, per_review))
    if per_place > MAX_SANE_PER_PLACE:
        raise ApifyError('%s reports $%.4f per place, outside the sane range. '
                         'Refusing to run.' % (ACTOR, per_place))
    return per_review, per_place, tier

# A kiosk is a second place to ORDER. It does not make the kitchen faster, so
# "slow" on its own must not score: the first live test scored 5D Steakhouse
# on "really slow tonight but it still took over an hour to get our food ...
# no one liked their food", and the copy would then have told the owner their
# reviews mention "the wait, not the food" about a review that complains
# about the food. A claim the reader can disprove by opening their own
# reviews page is worse than no claim.
#
# So the wait category needs the complaint to be about ordering. Either an
# unambiguous queue phrase, or a generic wait word standing near something
# that only exists at the ordering step.
QUEUE = re.compile(
    r'\b(long line|line was (so )?long|lines? out the door|'
    r'wait(ed|ing)? (in|on) line|wait(ed|ing)? to order|'
    r'line to order|standing in line|queue(d|ing)?|'
    r'(one|single|only one) (register|cashier|person) (open|working)|'
    r'no ?one (at|on) the (counter|register)|'
    r'\d+\s*(min|minute|minutes|hour|hours)\s*(wait|in line))\b', re.I)

WAIT_WORD = re.compile(
    r'\b(wait(ed|ing|s)?|slow(er|est|ly)?|took (forever|ages|for ?ever)|'
    r'backed up|held up)\b', re.I)

# Words that only turn up where an order is placed, not where it is cooked.
ORDER_CTX = re.compile(
    r'\b(line|lines|queue|counter|register|registers|cashier|cashiers|'
    r'till|order|ordering|kiosk|checkout|front)\b', re.I)

# Kept for the places that still want the old name.
WAIT = WAIT_WORD

ONLINE = re.compile(
    r'\b(online order|app order|mobile order|door ?dash|uber ?eats|grub ?hub|'
    r'delivery driver|pickup order|online orders?)\b', re.I)

PRIORITY = re.compile(
    r'\b(priorit(y|ise|ize|ised|ized)|ahead of|before (us|me|the)|first|'
    r'backed up|ignored (us|me)|while we (waited|stood))\b', re.I)

# "wrong" sits on either side of the thing it describes, and real reviews use
# both orders: "gave me the wrong bread" but also "gotten the bread wrong".
# Matching only the first shape missed two of the four accuracy quotes this was
# built from, so proximity is checked in both directions.
_ITEM = (r'(order|sandwich|sub|bread|item|drink|meal|food|thing|bowl|wrap|'
         r'size|topping|ingredient|cheese|meat)')
ACCURACY_NEAR = re.compile(
    r'\bwrong\b(?:\W+\w+){0,3}\W+' + _ITEM + r'|'
    + _ITEM + r'(?:\W+\w+){0,3}\W+\bwrong\b', re.I)
ACCURACY_PHRASE = re.compile(
    r'\b(incorrect|not what (i|we) ordered|missing|forgot(ten)? (the|my|our)|'
    r'mixed up|made it wrong|remake|had to send it back|'
    r'asked for .{0,20} (got|received|gave me))\b', re.I)

# Words taken from real reviews in the first sample rather than invented. The
# original list missed "impolite", which is what an actual target store's review
# used, so the store scored nothing.
STAFF = re.compile(
    r'\b(rude|impolite|unprofessional|disrespectful|condescending|'
    r'attitude|unfriendly|dismissive|ignored|uninterested|indifferent|'
    r'unhelpful|inconsistent service|bad service|worst (customer )?service|'
    r'poor service|terrible service|no one (greeted|acknowledged)|'
    r'(snapped|yelled) at|could ?n.t be bothered|complaining about)\b', re.I)

# "not rude", "never slow" -- cheap guard against the obvious inversions
NEGATED = re.compile(r'\b(not|never|nothing|no)\s+(\w+\s+){0,2}$', re.I)

# "can't wait to come back" is praise, not a complaint about queuing. In the
# first sample every one of these sat inside a 4- or 5-star review.
PRAISE = re.compile(
    r"(can'?t|cannot|could ?n'?t|couldnt)\s+wait|worth the wait|"
    r"no wait|without (a|any) wait|short wait|quick wait", re.I)

# The cheapest and strongest filter available, and it is free: a complaint lives
# in a low-starred review. Scoring 5-star reviews is what produced hits on
# "definitely won't be my last time" and "so glad I moved two blocks away".
MAX_STARS_FOR_COMPLAINT = 3

SEQUENCE = {
    'online_wait': 'B - reviews mention the wait (online orders)',
    'wait':        'B - reviews mention the wait',
    'accuracy':    'C - reviews mention order accuracy',
    'staff':       'B - reviews mention inconsistent service',
}


def where(rx, text, pad=70):
    """The first match that is not negated, with context around it.

    Returns '' when nothing matches, so it reads as false. Evidence used to
    be the first 160 characters of the matching review, which is not the same
    thing: on the 100-row pilot Austin's Pizza showed a quote about a pizza
    taking fifteen minutes while the word that actually scored it sat further
    down the review, and the row looked like a false positive when it was
    not. A claim nobody can check is a claim nobody should send.
    """
    for m in rx.finditer(text):
        if NEGATED.search(text[max(0, m.start() - 30):m.start()]):
            continue
        a, b = max(0, m.start() - pad), min(len(text), m.end() + pad)
        return ('...' if a else '') + text[a:b].strip() + ('...' if b < len(text) else '')
    return ''


def hit(rx, text):
    """True if rx matches somewhere it is not immediately negated."""
    return bool(where(rx, text))


def wait_where(text, window=45):
    """True only when the waiting complained about is waiting to ORDER.

    An unambiguous queue phrase counts on its own. A generic wait word counts
    only with an ordering word close by, because "slow" and "waited" cover
    the kitchen, the server and the queue alike, and a kiosk only answers the
    last of the three.
    """
    q = where(QUEUE, text)
    if q:
        return q
    for m in WAIT_WORD.finditer(text):
        if NEGATED.search(text[max(0, m.start() - 30):m.start()]):
            continue
        near = text[max(0, m.start() - window):m.end() + window]
        if ORDER_CTX.search(near):
            return near.strip()
    return ''


def classify(text, stars=None):
    """Return {category: the words that scored it} for one review.

    `stars` gates the whole thing: a complaint category is only credited to a
    review of 3 stars or fewer. Without that gate the word "wait" matches
    "can't wait to come back" and the copy ends up telling a well-reviewed
    restaurant that its guests complain about queuing.
    """
    t = text or ''
    if stars is not None:
        try:
            if float(stars) > MAX_STARS_FOR_COMPLAINT:
                return {}
        except (TypeError, ValueError):
            pass
    if PRAISE.search(t):
        t = PRAISE.sub(' ', t)
    cats = {}
    acc = where(ACCURACY_NEAR, t) or where(ACCURACY_PHRASE, t)
    if acc:
        cats['accuracy'] = acc
    st = where(STAFF, t)
    if st:
        cats['staff'] = st
    w = wait_where(t)
    if w:
        # the online-order collision is a sharper, separately-copy'd case
        if hit(ONLINE, t) and hit(PRIORITY, t):
            cats['online_wait'] = w
        else:
            cats['wait'] = w
    return cats


def _norm(s):
    # Accents are folded first. Without this the [^a-z0-9] sweep turns every
    # accented letter into a space, so Laduree never matched Ladurée and
    # Ri Ra never matched Rí Rá. On the 400-row run that threw away roughly
    # eighteen correct matches as "wrong place", each one already paid for.
    s = unicodedata.normalize('NFKD', (s or '').lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    # Apostrophes are dropped rather than turned into a space, so Luke's and
    # Lukes are one word. Splitting it gave "luke s lobster", which shares no
    # token with "lukes lobster" and lost a real match.
    s = re.sub(r"['‘’´`]", '', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


# Words that name a kind of restaurant rather than a restaurant. Two places
# sharing only these share nothing: on the first live test "101 Beer Kitchen"
# was matched to "101 Craft Kitchen" on `101` and `kitchen` alone.
# Written out, so Williamson Bros. and Williamson Brothers are one name.
SAME_WORD = {'bros': 'brothers', 'bro': 'brothers', 'co': 'company',
             'bbq': 'barbecue', 'bar b q': 'barbecue', 'barbeque': 'barbecue',
             'st': 'saint', 'mt': 'mount', 'pt': 'point', 'kc': 'kansas city',
             'nyc': 'new york', 'n': 'and', 'hotpot': 'hot pot'}

GENERIC = {
    'the', 'and', 'co', 'company', 'llc', 'inc', 'ltd', 'of', 'at', 'on',
    'restaurant', 'restaurants', 'kitchen', 'cafe', 'caffe', 'coffee', 'bar',
    'grill', 'grille', 'bistro', 'house', 'tavern', 'lounge', 'deli',
    'delicatessen', 'bakery', 'pizzeria', 'pizza', 'steakhouse', 'eatery',
    'diner', 'pub', 'brewing', 'brewery', 'roasters', 'roastery', 'shop',
    'bagels', 'donuts', 'creamery', 'juice', 'smoothie', 'tea', 'bbq',
    'sandwich', 'sandwiches', 'burger', 'burgers', 'taco', 'tacos', 'sushi',
    'noodle', 'noodles', 'wings', 'chicken', 'seafood', 'market', 'market',
    'food', 'foods', 'catering', 'express', 'place', 'spot', 'room', 'club',
}


def _expand(words):
    out = []
    for w in words:
        out.extend(SAME_WORD.get(w, w).split())
    return out


def _distinctive(name):
    """The words in a name that could only belong to this business, in order.

    A list, not a set, because the first of them is the one that carries the
    name: Blue Barn Gourmet and Green Barn Gourmet share two words out of
    three and are different restaurants, and only the leading word says so.
    """
    out = []
    for w in _expand(_norm(name).split()):
        if w in GENERIC:
            continue
        if w.isdigit():          # a street number or a year names nothing
            continue
        out.append(w)
    return out


def _digits(name):
    """Digit runs in a name. 600 Degrees and 700 Degrees are not the same."""
    return set(re.findall(r'\d+', name or ''))


def same_place(wanted, got):
    """Is the place Google returned the one we asked about?

    The query is a name and a town, which is not a key. "Dunkin Westerville"
    can land on any of several stores, and a review signal read off the wrong
    store becomes a sentence in an email telling a real operator what their
    own guests said. That is worse than wasting the money, so a result that
    does not match is thrown away unscored.

    Matching is on the distinctive words only. Overlap on the whole name was
    the first rule and it was too kind: "101 Beer Kitchen" and "101 Craft
    Kitchen" share two words out of three and are different restaurants.
    Beer and Craft are the only words that carry the name, and they differ.
    """
    a, b = _norm(wanted), _norm(got)
    if not a or not b:
        return False
    if a == b:
        return True
    # A number in the name is part of the name: without this "600 Degrees
    # Pizzeria" matches "700 Degrees Pizzeria", a different shop. Only when
    # BOTH carry a number, though. Google often holds the branch suffix we do
    # not ("Birch Coffee" vs "Birch Coffee 96th Street"), and treating a
    # missing number as a mismatch threw those away.
    dw, dg = _digits(wanted), _digits(got)
    if dw and dg and dw != dg:
        return False
    if a in b or b in a:
        return True
    da, db = _distinctive(wanted), _distinctive(got)
    if not da or not db:
        # Nothing but generic words on one side, so the name cannot settle it.
        return a == b
    # The leading distinctive word is the brand. If those differ, the rest of
    # the overlap is category words and proves nothing.
    if da[0] != db[0]:
        return False
    # Every distinctive word of the shorter name must appear in the longer
    # one. A 60 per cent overlap was the rule before and let "Saint Frank
    # Coffee" through as "Saint Francis Fountain" on the shared Saint. This
    # still allows the real case, where Google holds a longer version of the
    # same name: Onyx Coffee Lab -> Onyx Coffee Lab Rogers.
    sa, sb = set(da), set(db)
    small = sa if len(sa) <= len(sb) else sb
    return small <= (sa & sb)


def fetch_place(name, where, token, max_reviews, review_filter='', tries=3):
    """One place and its reviews.

    Returns (reviews, place_title, total_reviews, error). error is None on
    success and a short string otherwise. The first version returned [] for
    every failure, so a dead token, a 403 or a rate limit all scored as "this
    restaurant has no complaints" and a wholly broken run would have looked
    like a finding.

    A dropped connection is retried. The run-sync call holds the socket open
    for as long as the actor takes, and on the 400-row run 126 of them died
    mid-flight. The actor had already started on Apify's side, so every one
    of those was paid for and thrown away.
    """
    url = ('https://api.apify.com/v2/acts/{}/run-sync-get-dataset-items'
           '?token={}'.format(ACTOR, token))
    payload = {
        'searchStringsArray': ['%s %s' % (name, where)],
        # Without this the actor returns every place the search matches, each
        # one billed and each one carrying its own reviews. The schema's
        # default is empty, which means no limit, so one row could have cost
        # fifty rows' worth.
        'maxCrawledPlacesPerSearch': 1,
        'maxReviews': max_reviews,
        'maxImages': 0,
        'maxQuestions': 0,
        # Reviewer names, ids, profile and photo URLs. We score the text of
        # the review and never use the person, so there is no reason to hold
        # personal data about people who have not contacted us. Defaults True.
        'scrapeReviewsPersonalData': False,
        # A closed restaurant cannot buy a kiosk and still bills as a place.
        'skipClosedPlaces': True,
        'language': 'en',
        'reviewsSort': 'newest',
    }
    if review_filter:
        # Google searches the place's whole review history for these words,
        # not just the page we would otherwise read. A queue complaint from
        # 300 reviews ago is invisible to a 20-review window and plain here.
        payload['reviewsFilterString'] = review_filter

    r = None
    for i in range(tries):
        try:
            r = requests.post(url, json=payload, timeout=900)
            break
        except Exception as e:
            if i == tries - 1:
                return [], '', 0, type(e).__name__
            time.sleep(5 * (i + 1))
    if r.status_code >= 300:
        return [], '', 0, 'HTTP %d' % r.status_code
    try:
        items = r.json() or []
    except ValueError:
        return [], '', 0, 'bad JSON'
    if not items:
        return [], '', 0, 'no place found'
    place = items[0]
    title = place.get('title') or ''
    total = int(place.get('reviewsCount') or 0)
    if not same_place(name, title):
        return [], title, total, 'wrong place'
    revs = place.get('reviews')
    if revs is None:
        # Older builds flatten reviews into their own dataset items.
        revs = [x for x in items if x.get('text') is not None
                and x.get('stars') is not None]
    return revs or [], title, total, None


def score_filtered(reviews, total, min_mentions, max_share=0.25):
    """Scoring when Google was asked for only the reviews containing a word.

    Unfiltered, the denominator is the reviews we read and a category needs a
    3 per cent share of them. That cannot work here: every review returned
    contains the filter word, so every share would be near 100 per cent.

    What the filter buys instead is reach. Google searches the place's entire
    review history, so a queue complaint from three hundred reviews ago is
    visible where a twenty-review window would never have shown it. The count
    is therefore the evidence, and the place's own review total is only used
    the other way round, as a ceiling: if a quarter of everything ever
    written about a restaurant is one complaint, the filter has matched
    something generic rather than found a pattern.
    """
    counts = collections.Counter()
    evidence = {}
    pairs = [((rv.get('text') or rv.get('reviewText') or ''), rv.get('stars'))
             for rv in reviews]
    pairs = [(t, st) for t, st in pairs if t.strip()]
    for t, st in pairs:
        for c, quote in classify(t, st).items():
            counts[c] += 1
            evidence.setdefault(c, quote)

    n = len(pairs)
    order = ['online_wait'] + sorted(
        [c for c in counts if c != 'online_wait'],
        key=lambda c: counts[c], reverse=True)
    for c in order:
        if counts[c] < min_mentions:
            continue
        if total and counts[c] / float(total) > max_share:
            continue
        share = (counts[c] / float(total)) if total else 0.0
        return c, share, counts, evidence.get(c, ''), n
    return None, 0.0, counts, '', n


def score(reviews, min_reviews, min_mentions, min_share):
    """reviews -> (category, share, counts, evidence) or (None, 0, counts, '')."""
    counts = collections.Counter()
    evidence = {}
    pairs = [((rv.get('text') or rv.get('reviewText') or ''), rv.get('stars'))
             for rv in reviews]
    pairs = [(t, s) for t, s in pairs if t.strip()]
    texts = [t for t, _ in pairs]
    for t, st in pairs:
        for c, quote in classify(t, st).items():
            counts[c] += 1
            evidence.setdefault(c, quote)

    n = len(texts)
    if n < min_reviews:
        return None, 0.0, counts, '', n

    # online_wait wins on sight: it is the most specific claim we can make and
    # the copy for it is materially different from generic wait.
    order = ['online_wait'] + sorted(
        [c for c in counts if c != 'online_wait'],
        key=lambda c: counts[c], reverse=True)
    for c in order:
        if counts[c] < min_mentions:
            continue
        share = counts[c] / n
        if share >= min_share:
            return c, share, counts, evidence.get(c, ''), n
    return None, 0.0, counts, '', n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='review_signal.csv')
    ap.add_argument('--name-col', default='restaurant')
    ap.add_argument('--city-col', default='city')
    ap.add_argument('--state-col', default='state',
                    help='added to the query. "Dunkin Westerville" on its own '
                         'picks a store more or less at random.')
    ap.add_argument('--max-reviews', type=int, default=20,
                    help='per store. Google surfaces ~20-25 to its own '
                         'summary, and 20 still scores at the 3 percent '
                         'share threshold while halving the bill.')
    ap.add_argument('--min-reviews', type=int, default=10,
                    help='reviews WITH TEXT, which is roughly half of what a '
                         'place returns: asking for 20 gave 10, 12 and 14 on '
                         'the first live test, so a floor of 15 rejected every '
                         'one. --min-mentions is what actually stops a single '
                         'complaint in a handful of reviews from scoring.')
    ap.add_argument('--min-mentions', type=int, default=2)
    ap.add_argument('--min-share', type=float, default=0.03)
    ap.add_argument('--filter', default='',
                    help='ask Google for only the reviews containing these '
                         'words, searched across the place\'s whole history '
                         'rather than the last page. Changes the scoring: see '
                         'score_filtered.')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--yes', action='store_true',
                    help='required before anything is spent')
    ap.add_argument('--max-spend', type=float, default=DEFAULT_MAX_SPEND,
                    help='refuse to start if the worst case exceeds this')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    todo = [r for r in rows if r.get(a.name_col)]
    if a.limit:
        todo = todo[:a.limit]

    token = os.environ.get('APIFY_TOKEN')
    if not token:
        sys.exit('missing APIFY_TOKEN')

    per_review, per_place, tier = prices(token)
    worst = a.max_reviews * per_review + per_place
    est = len(todo) * worst
    print('{} rows, {} with a name, up to {} reviews each'.format(
        len(rows), len(todo), a.max_reviews))
    print('live price at {} tier: ${:.5f}/review, ${:.5f}/place '
          '(place + details + start)'.format(tier, per_review, per_place))
    print('worst case per row: ${:.4f}'.format(worst))
    print('worst case for this run: ${:.2f}'.format(est))
    print('spend cap for this run: ${:.2f}'.format(a.max_spend))

    if a.dry_run:
        for r in todo[:5]:
            print('  q: {} {} {}'.format(r.get(a.name_col, ''),
                                         r.get(a.city_col, ''),
                                         r.get(a.state_col, '')))
        print('\n--dry-run, nothing sent.')
        return
    if not a.yes:
        sys.exit('\nthis run spends money. re-run with --yes once the numbers '
                 'above look right.')
    if est > a.max_spend:
        sys.exit('\nworst case ${:.2f} is over the ${:.2f} cap. Lower --limit '
                 'or raise --max-spend deliberately.'.format(est, a.max_spend))

    fields = list(rows[0].keys())
    for extra in ('reviews_read', 'reviews_total', 'review_category',
                  'review_share', 'review_counts', 'review_evidence',
                  'review_place', 'review_error', 'sequence'):
        if extra not in fields:
            fields.append(extra)

    stats = collections.Counter()
    spent, done, fails, run = 0.0, 0, 0, 0
    # Written row by row, not once at the end. The first version held the
    # whole file in memory and wrote it after the loop, so an interruption at
    # row 90 of 100 threw away ninety rows that had already been paid for.
    out = open(a.out, 'w', newline='', encoding='utf-8')
    w = csv.DictWriter(out, fieldnames=fields, extrasaction='ignore')
    w.writeheader()
    try:
        for r in rows:
            if not r.get(a.name_col) or (a.limit and done >= a.limit):
                w.writerow(r)
                continue
            # Checked every row, not once before the loop. Checked only at the
            # start it is a forecast; checked here it is a brake.
            if spent + worst > a.max_spend:
                print('stopping: ${:.2f} spent, and one more row could take '
                      'it past the ${:.2f} cap.'.format(spent, a.max_spend))
                w.writerow(r)
                continue
            reviews, title, total, err = fetch_place(
                r.get(a.name_col, ''),
                '{} {}'.format(r.get(a.city_col, ''),
                               r.get(a.state_col, '')).strip(),
                token, a.max_reviews, a.filter)
            run += 1
            spent += per_place + len(reviews) * per_review
            if err:
                fails += 1
                stats['failed: ' + err] += 1
                r['review_error'] = err
                r['review_place'] = title
                w.writerow(r)
                out.flush()
                # A dead token, a renamed actor or a 403 fails every call the
                # same way, and the old code scored each one as "this
                # restaurant has no complaints". Ten failures and nothing else
                # is a broken run, not a finding.
                if run >= 10 and fails == run:
                    print('stopping: the first {} calls all failed ({}). Fix '
                          'that before spending more.'.format(run, err))
                    break
                time.sleep(0.2)
                continue
            if a.filter:
                cat, share, counts, quote, n = score_filtered(
                    reviews, total, a.min_mentions)
            else:
                cat, share, counts, quote, n = score(
                    reviews, a.min_reviews, a.min_mentions, a.min_share)
            r['reviews_read'] = n
            r['reviews_total'] = total
            r['review_place'] = title
            r['review_category'] = cat or ''
            r['review_share'] = '{:.3f}'.format(share) if cat else ''
            r['review_counts'] = ';'.join('{}={}'.format(k, v)
                                          for k, v in counts.most_common())
            r['review_evidence'] = quote
            r['sequence'] = SEQUENCE.get(cat, '') if cat else ''
            if cat:
                stats[cat] += 1
            elif a.filter:
                stats['no_signal' if n else 'nothing matched the filter'] += 1
            else:
                stats['too_few_reviews' if n < a.min_reviews
                      else 'no_signal'] += 1
            done += 1
            w.writerow(r)
            out.flush()
            if done % 10 == 0:
                print('  {}/{} scored, ${:.2f} spent'.format(
                    done, len(todo), spent), flush=True)
            time.sleep(0.2)
    finally:
        out.close()
    print('')
    print('actually spent: ${:.2f} over {} calls ({} failed)'.format(
        spent, run, fails))

    print('\nscored {} stores'.format(done))
    for k, n in stats.most_common():
        print('  {:24s} {:5d}  {:.0%}'.format(k, n, n / max(1, done)))
    assigned = sum(v for k, v in stats.items() if k in SEQUENCE)
    print('\n  mailable on a review signal  {} ({:.0%})'.format(
        assigned, assigned / max(1, done)))
    print('\n-> {}'.format(a.out))
    print('Rows with an empty sequence are NOT mailable on this signal. Leave '
          'them out rather than downgrading the threshold.')


if __name__ == '__main__':
    main()
