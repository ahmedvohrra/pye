"""Render each contact's actual email copy onto their row.

This is the Clay-table idea: a row is not just data about a prospect, it is the
prospect plus the exact email they will receive. If you cannot read the email on
the row, you cannot check it, and unchecked merge fields are how "Hi ," gets
sent to four thousand people.

Two variants exist for every sequence:

  named     the row has a real first name        -> "Hi Sara,"
  no-name   it does not, or it is a role inbox   -> no greeting, open on the
                                                    observation instead

The no-name variant is not a downgrade. 894 of our rows have no name, and many
addresses are `info@` or `catering@`. Nobody is called Info, and greeting a
shared inbox by a personal name reads as a mailmerge the moment it lands.

A row only gets copy if it has a sequence. No signal, no copy, no send.

  python render_copy.py ../master.csv -o ../master_with_copy.csv
"""
import argparse
import csv
import os
import re

# State minimum wages in force on 2026-10-28, for the labour-cost line in
# sequence A. Only states where the figure is high enough to be worth saying:
# quoting the federal $7.25 to a Texas operator argues AGAINST us.
#
# California is the fast-food minimum under AB 1228, $20.00 since April 2024,
# which applies to chains of 60+ locations nationally. It is quoted as the
# fast-food rate on purpose because that is what this audience actually pays.
# An earlier draft used $20.70; that was a PROPOSED increase and no source
# confirms it passed, so it is not used.
#
# MONTHLY = 8 hours x 21 days, rounded to the nearest hundred, and the copy
# says "before payroll tax" because this is the wage alone.
MIN_WAGE = {
    'CA': ('$20', 3400, "California's fast-food minimum"),
    'WA': ('$16.66', 2800, "Washington's minimum"),
    'NY': ('$16.50', 2800, "New York's minimum"),
    'CO': ('$14.81', 2500, "Colorado's minimum"),
    'AZ': ('$14.70', 2500, "Arizona's minimum"),
    'OR': ('$14.70', 2500, "Oregon's minimum"),
    'IL': ('$15', 2500, "Illinois' minimum"),
    'MA': ('$15', 2500, "Massachusetts' minimum"),
    'NJ': ('$15.49', 2600, "New Jersey's minimum"),
    'MD': ('$15', 2500, "Maryland's minimum"),
}

STATE_NAMES = {
    'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas',
    'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut',
    'DE': 'Delaware', 'DC': 'Washington DC', 'FL': 'Florida',
    'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho', 'IL': 'Illinois',
    'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas', 'KY': 'Kentucky',
    'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
    'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota',
    'MS': 'Mississippi', 'MO': 'Missouri', 'MT': 'Montana',
    'NE': 'Nebraska', 'NV': 'Nevada', 'NH': 'New Hampshire',
    'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
    'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio',
    'OK': 'Oklahoma', 'OR': 'Oregon', 'PA': 'Pennsylvania',
    'RI': 'Rhode Island', 'SC': 'South Carolina', 'SD': 'South Dakota',
    'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah', 'VT': 'Vermont',
    'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia',
    'WI': 'Wisconsin', 'WY': 'Wyoming',
}

HARDWARE = "You don't pay for the hardware. We do."

# Jegil's own named reference, given 2026-10-09 and approved by him in the
# touch-1 rewrite the same evening. It names no POS on purpose: SkyTab is 11
# of our 1,300 rows and Toast is 246, so a proof line that mentions SkyTab
# would be dead weight on 99% of the list. Seventeen is spelled out because
# "30 Burgers runs Pye across 17 locations" puts two numerals in one short
# sentence and reads as two statistics rather than a company name.
# The offer paragraph, approved by Jegil on 2026-10-11 in the SkyTab email.
# Every sequence uses it unchanged: only the observation above it differs, so
# the sequences cannot drift apart again and one edit reaches all of them.
OFFER = ("Pye's kiosk takes walk-in orders at the counter, cash or card. "
         + HARDWARE)

# What the 897 no-name rows open with. Deliberately not "Hi," on its own:
# a greeting with nothing after it is what a failed merge looks like, and
# people have seen enough of those to recognise it.
GREETING_NO_NAME = 'Hi there,'

PROOF = "30 Burgers runs Pye in all seventeen of their restaurants."

# Same-brand proof for the 148 Dunkin' franchisees in sequence D, who are all
# "signed, not yet open" and buying equipment right now. Deliberately states
# where one kiosk is, not that Dunkin' uses Pye: Pye is not an approved
# Dunkin' vendor yet, so anything that implies a brand-level deal collapses
# on the first reply that asks.
PROOF_DUNKIN = ("There's a Pye kiosk running in the Dunkin' at "
                "Meadowlands Racetrack.")

# The restaurant name is the brand itself on FDD rows, so this is an exact
# match rather than a substring: "Dunkin Donuts of Smithtown" is a different
# kind of row and is not assumed to be covered by the Meadowlands install.
DUNKIN_NAMES = {'dunkin', 'dunkin donuts', 'dunkin brands'}


def proof_for(row):
    """Which proof line this row has earned. Evidence, not guesswork."""
    n = (row.get('restaurant') or '').lower().replace("'", '').strip(" .,")
    return PROOF_DUNKIN if n in DUNKIN_NAMES else PROOF

# Jegil asked for this on 2026-10-09 and confirmed the scarcity is not real
# when Ahmed put the question to him directly. It is his company, his offer
# and his name on the email, and he was told plainly before he decided. It
# goes in touch 1 and nowhere else: repeating it on all four touches is what
# makes a sequence read as a blast.
CLOSE = "We have a limited number of free kiosks left. Worth ten minutes?"

# Pye's quick-service landing page. Never in touch 1 (links in a
# first cold email cost deliverability); it goes where the copy
# talks about what the kiosk looks like.
LANDING = "https://lp.mypyepos.com/quick-service-restaurant/"

# Jegil's scheduling page, given 2026-10-10. It goes in touch 3 and nowhere
# earlier. Touch 1 asks for a reply rather than a click on purpose: a reply
# from a stranger is worth more than a booking, it tells us the address is
# live and a human read it, and a link in a first cold email from a domain
# registered on 11 September is the single most expensive thing we could add.
# By touch 3 the thread has two prior emails behind it and a link is cheap.
BOOKING = "https://meetings.hubspot.com/jegil"

# CAN-SPAM wants two things in every commercial email: a real postal address
# and a working way to opt out. Address from Jegil, 2026-09-24. The opt-out is
# a reply rather than a link because these send as plain text with no tracking,
# and a lone link in a cold email is what most spam filters are looking for. A
# reply-based opt-out only counts if it is actually honoured, so stop_on_reply
# is on in every campaign and anyone who asks gets suppressed by hand.
# Who signed it. Added 2026-10-10, and it has to be a variable rather
# than a name: every campaign rotates all nine mailboxes, which belong to
# THREE people (Jegil Dugger, Littrell Mejares, Rodrigo Sagastume). Two
# thirds of every send leaves from Littrell's or Rodrigo's address, so a
# hardcoded "Best, Jegil" would sign mail those two sent, and a reply
# addressed to Jegil would land in somebody else's inbox. Instantly
# resolves this one per sending account at send time.
#
# Jegil's own signature block was offered and declined: five links and a
# logo image in a first cold email from a domain registered on 11
# September. The links belong in touch 3, where LANDING and BOOKING
# already sit, and an image from an unknown sender renders as a broken
# box in most clients.
SIGNOFF = '\n\nBest,\n{{sendingAccountFirstName}}'

FOOTER = ("\n\n--\nPye, 3552 Lorna Ridge Drive, Hoover AL 35216\n"
          "Not for you? Reply and I'll stop.")
# Reworded 2026-10-14. It used to script the reply: "Reply 'no thanks'
# and I won't write again." Nobody types the words a stranger tells them
# to, and the quote marks made it read as a form field rather than a
# sentence. CAN-SPAM needs a clear way to opt out, not a prescribed
# phrase, and stop_on_reply halts the sequence on ANY reply anyway.


# 'la' is deliberately not here. It collides with the Spanish article, and La
# Taqueria is a more common shape in this list than a place calling itself LA.
KEEP_UPPER = {
    'bbq', 'nyc', 'sf', 'dc', 'usa', 'us', 'uk', 'ii', 'iii', 'iv',
    'kfc', 'tcby', 'ihop', 'bk', 'mrs', 'jr', 'sr', 'pb', 'nola', 'atx',
    'dmv', 'cbd', 'ny', 'dfw', 'byob', 'pdx', 'stl',
}
# English function words only. Spanish and Italian articles are deliberately
# absent: US restaurants brand themselves Tacos El Gordo and La Taqueria, with
# the article capitalised, and getting that wrong is more visible than the
# alternative.
LOWER_SMALL = {'a', 'an', 'and', 'at', 'by', 'for', 'in', 'of', 'on', 'or',
               'the', 'to'}
LEGAL_SUFFIX = re.compile(
    r'[\s,]+(l\.?l\.?c\.?|inc\.?|incorporated|corp\.?|corporation|ltd\.?|'
    r'l\.?p\.?|p\.?c\.?)\s*$', re.I)


# Suffixes a human would never say out loud. Read off the 1,016 distinct
# opening lines on 2026-10-10:
#
#   "You run Yogurt Mill Corporate Office in Modesto and a few more."
#   "You run Tailgate Brewery Headquarters in Nashville and a few more."
#
# Both are real operators whose harvested name carries the office label.
OFFICE_TAIL = re.compile(
    r'[\s,-]+(corporate\s+office|corporate\s+hq|corporate|headquarters|hq|'
    r'home\s+office|main\s+office)\.?$', re.I)


# "Co." is how a business registers, not how anyone speaks. "You're running
# Square at Prickly Pear Coffee Co." reads like a database field; "at Prickly
# Pear Coffee" reads like a person. Spelled-out "Company" is left alone,
# because Boise Fry Company and Zen Coffee Company are genuinely what those
# places are called, and so are Group and Bros.
#
# The guard matters as much as the rule: shortening must not create ambiguity.
# "Sushi & Co" would become "Sushi", which identifies nobody, so anything
# that would collapse to a single word keeps its ending.
TRADING_TAIL = re.compile(r'(?:^|[\s,])\s*(?:&\s*)?co\.?$', re.I)

# A word that cannot end the name, because it governs whatever followed it.
# "Lorenzo's of Guilford" in Guilford is not a branch suffix the way
# "Macrina Bakery - Belltown" is: the city is the object of "of", and taking
# it away rendered "You're running SpotOn at Lorenzo's of."
DANGLING_TAIL = re.compile(
    r'\b(?:of|at|on|in|by|for|from|the|a|an|and|de|del|della|du|da|di|'
    r'la|le|los|las|el)$|[&+]$', re.I)


def drop_trading_tail(n):
    short = TRADING_TAIL.sub('', n).strip(' ,&')
    return short if len(short.split()) >= 2 else n


def tidy_name(name, city=''):
    """The trading name as it should read inside OUR sentence.

    display_name() fixes how the name was typed. This fixes how it sits in a
    sentence, which is a different question and used to be answered only for
    sequence H, inside fill(). Reading every rendered line showed the rest of
    the list needed it too:

      "You're running Toast at Cafe Americano | Paris."      a pipe, mid-sentence
      "You're running Square at Prickly Pear Coffee Co.."    name ends in a full stop
      "You run JOEY Bellevue in Bellevue and a few more."    the city, twice
      "You run Snakes & Lattes Chicago in Chicago ..."       same
      "You're running Square at Macrina Bakery - Belltown."  a branch, not a brand

    Nothing here guesses. Each rule removes a thing that is demonstrably not
    part of what the operator calls the business.
    """
    n = (name or '').strip()
    # a branch or location bolted on with a separator
    n = re.split(r'\s+[-\u2013\u2014|@]\s+|\s*\(', n)[0].strip() or n
    n = OFFICE_TAIL.sub('', n).strip()
    n = drop_trading_tail(n)
    # the city repeated: "JOEY Bellevue" written to someone in Bellevue
    c = (city or '').strip()
    if c and len(n) > len(c) + 1 and n.lower().endswith(' ' + c.lower()):
        stem = n[:-(len(c) + 1)].strip()
        # Only when the city is really a branch suffix. Whatever is left has
        # to be able to end the sentence on its own, so a stem ending in a
        # preposition, article or conjunction keeps its city.
        if stem and not DANGLING_TAIL.search(stem):
            n = stem
    # a separator stranded by the branch or city removal, which the split
    # above misses when it is not spaced on both sides:
    # "Hi-Ho Burgers and Brews- Fargo" -> "Hi-Ho Burgers and Brews-"
    n = n.rstrip(' -–—|&+,').strip() or n
    # a trailing full stop would double the one our sentence supplies
    n = n.rstrip('.').strip() or (name or '').strip()
    return n


def display_name(name):
    """The trading name as a human would type it into an email.

    Harvested names arrive as they sit in a licence register: ALL CAPS, with the
    legal suffix attached and stray double spaces. "5411 EMPANADAS runs its own
    online ordering" reads like a mail merge, because it is one.

    Two rules, both conservative:

      * strip only a trailing LLC / INC / CORP / LTD. Not "Company" -- Boise Fry
        Company and Zen Coffee Company are what those places are called.
      * title-case only when the name is entirely upper case. A name that is
        already mixed case was typed by somebody and is left alone, so iHop,
        b.patisserie and IHOP-as-written all survive.
    """
    n = ' '.join((name or '').split())
    prev = None
    while n != prev:                       # "RESTAURANT, INC., LLC" happens
        prev = n
        n = LEGAL_SUFFIX.sub('', n).rstrip(' ,')
    if not n:
        return ''
    if not n.isupper():
        return n
    out = []
    for i, w in enumerate(n.split(' ')):
        low = w.lower().strip('.,&')
        if low in KEEP_UPPER:
            out.append(w)
        elif low in LOWER_SMALL and i:
            out.append(w.lower())
        else:
            out.append(w.capitalize() if "'" not in w
                       else w[0] + w[1:].lower())
    return ' '.join(out)


def _load_overrides():
    """Hand-checked trading names, keyed by domain.

    display_name() fixes what is mechanical: ALL CAPS, a legal suffix, stray
    spaces. It cannot fix a name that is wrong in a way only a person can see --
    "BANGKOK STREET Thai Street Food" is a name plus its tagline, and "SOMA
    Restaurant & Bar" is correct exactly as written. A short reviewed list is
    the honest tool for that difference, and preflight is what surfaces the
    candidates.
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'name_overrides.csv')
    out = {}
    if os.path.exists(path):
        for r in csv.DictReader(open(path, encoding='utf-8-sig')):
            d = (r.get('domain') or '').strip().lower()
            if d and (r.get('name') or '').strip():
                out[d] = r['name'].strip()
    return out


NAME_OVERRIDES = _load_overrides()


def _host(value):
    v = (value or '').strip().lower()
    v = re.sub(r'^[a-z]+://', '', v).split('/')[0].split('?')[0]
    return v[4:] if v.startswith('www.') else v


def _titlecase_city(c):
    c = (c or '').strip()
    return c if not c or c[0].isupper() else c.title()


# Each sequence: subject, then the four touches. {fields} are filled per row.
# The `no_name` opener replaces the greeting line when there is no first name.
SEQUENCES = {
    'A - hiring counter staff': {
        'subject': 'counter roles in {city_l}',
        'greeting': 'Hi {first_name},',
        'no_name_note': 'opens straight on the observation',
        'touches': [
            # Context, offer, proof, ask. The offer sentence carries the
            # staffing bridge, because without it the proof line arrives
            # before the reader has connected a kiosk to the role they are
            # trying to fill.
            "You're hiring counter staff at {restaurant}.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            # The objection this email provokes is "are you telling me to fire
            # people". Answer it in the same breath as the catch, which every
            # other sequence answers here too.
            "Counter roles don't stay filled. Someone calls out, quits, or "
            "moves on, and you're posting the same job a month later.\n\n"
            "A kiosk doesn't miss a shift. You still staff the counter when "
            "you want to, you're just not forced to. We cover the hardware "
            "cost.\n\n"
            # The labour arithmetic lives HERE, not in touch 1. Opening a cold
            # email by pricing the employee someone is trying to hire is the
            # line that gets an angry reply, and an angry reply on a five-week
            # -old domain costs more than the lead is worth. By this point the
            # sentence above has already said we are not telling them to cut
            # staff, which earns the right to do the sum.
            "{wage_line}The kiosk is not a replacement for that, it is cover "
            "for the shifts you cannot fill.\n\n"
            "Want me to show you how it works?",

            "You don't replace your POS. Pye runs on top of it, so your menu, "
            "reporting and back office stay where they are.\n\n"
            "It fits on a wall, a countertop or free standing. Here's what it "
            "looks like: " + LANDING + "\n\n"
            "Worth ten minutes? You can pick a time here: " + BOOKING,

            "I'll leave it here. If counter staffing gets harder, reply and "
            "I'll pick it back up.",
        ],
    },
    'B - reviews mention the wait': {
        'subject': 'reviews in {city_l}',
        'greeting': 'Hi {first_name},',
        'touches': [
            "A few recent reviews on {restaurant} mention the wait, not the "
            "food.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            "Adding someone at the counter fixes one shift and adds payroll "
            "permanently. That's the trade nobody wants to make.\n\n"
            "A kiosk adds a second place to order instead.\n\n"
            "Want to see how that changes the line?",

            "Wait complaints cluster in your busiest hour. That's the hour the "
            "store makes its money, and the hour it can least afford someone "
            "leaving the line.\n\n"
            "Worth a look?",

            "I'll leave it here. If the waits keep showing up in reviews, "
            "reply and I'll pick it back up.",
        ],
    },
    'B - reviews mention the wait (online orders)': {
        'subject': 'online orders in {city_l}',
        'greeting': 'Hi {first_name},',
        'touches': [
            "Recent reviews on {restaurant} mention the wait at the counter, "
            "because online orders get made first.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            "The register can only run one line at a time, whether it's a phone "
            "order or someone standing in front of it.\n\n"
            "A kiosk doesn't pull from that same line. Online orders and "
            "walk-ins stop competing for the same screen.\n\n"
            "Want to see how that changes the line?",

            {'multi':
                "This shows up store by store, but it's hard to see without "
                "pulling each review by hand.\n\n"
                "Pye tracks order volume by channel, so you can see which "
                "locations are getting squeezed by online orders and which "
                "aren't.\n\n"
                "Want that laid out?",
             'single':
                "You can feel this at the counter but it's hard to prove, "
                "because nothing separates a walk-in from an app order once "
                "they are both on the same screen.\n\n"
                "Pye splits order volume by channel, so you can see what share "
                "of your busiest hour is online.\n\n"
                "Want that laid out?"},

            "I'll leave it here. If online orders keep backing up the counter, "
            "reply and I'll pick it back up.",
        ],
    },
    'B - reviews mention inconsistent service': {
        'subject': 'reviews in {city_l}',
        'greeting': 'Hi {first_name},',
        'touches': [
            "A few recent reviews on {restaurant} mention inconsistent service "
            "by the staff, not the food.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            "The counter is the one interaction a guest can't skip. If it's a "
            "rough shift, they feel it before they taste the food.\n\n"
            "A kiosk gives guests a way to order that doesn't depend on how the "
            "shift is going.\n\n"
            "Should I send how this works?",

            "A service complaint isn't just one bad visit. It sits in a review "
            "for years and shapes what the next guest expects before they even "
            "walk in.\n\n"
            "A kiosk takes the register out of that story, so what's written "
            "about you is about the food, not one rough shift.\n\n"
            "Is that worth fixing before the next one lands?",

            "I'll leave it here. If the pattern keeps showing up in reviews, "
            "reply and I'll pick it back up.",
        ],
    },
    'C - reviews mention order accuracy': {
        'subject': 'reviews in {city_l}',
        'greeting': 'Hi {first_name},',
        'touches': [
            "A few recent reviews on {restaurant} mention orders coming back "
            "wrong.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            "A wrong order costs you twice. Once to remake it, once when it "
            "shows up in a review that sits there for years.\n\n"
            "The remake is the cheap half.\n\n"
            "Want to see how that adds up?",

            "Accuracy slips fastest in the hours you're busiest, because that's "
            "when orders get taken quickest.\n\n"
            "A second ordering point takes the pressure off without adding a "
            "person.\n\n"
            "Does that match what you see?",

            "I'll leave it here. If the wrong-order pattern keeps showing up, "
            "reply and I'll pick it back up.",
        ],
    },
    # ------------------------------------------------------------------
    # The five live sequences, rewritten 2026-10-10 to the shape Jegil
    # approved over WhatsApp on 2026-10-09.
    #
    # The old copy opened on an observation and closed on a soft question
    # ("Worth digitising the counter if the hardware costs you nothing?").
    # Jegil's note was that it should be more direct and should carry
    # urgency. His own draft was not in fact more direct, it was more
    # salesy: it opened "I wanted to reach out about", stacked three
    # benefits into one sentence and dropped the diagnostic question. What
    # survived the back and forth is this order, which is his point about
    # the offer coming early and mine about proof needing something to
    # vouch for:
    #
    #   1  one line of context, so it cannot read as a blast
    #   2  the offer: what the kiosk does, and that the hardware is free
    #   3  the proof: a named operator
    #   4  the ask: limited free kiosks, ten minutes
    #
    # Proof sits AFTER the offer, not before. A reader who does not yet
    # know what Pye is hits "30 Burgers runs Pye" and thinks "runs what?"
    #
    # Touches 2-4 keep their purpose and were tightened, not rewritten.
    # The scarcity line appears once, in touch 1. Touch 2 answers the
    # question free hardware always raises, which is where that belongs:
    # a first email explaining our business model is answering an
    # objection the reader has not made yet.
    # ------------------------------------------------------------------
    'D - opening a location': {
        # This copy claimed a new opening, but Item 20 holds several tables
        # and we read more than one of them. Of the 156 rows here, 110 are
        # transfers (someone who bought a store that was already trading) and
        # 31 are development agreements. Only 15 signed for a store that has
        # not opened. So "you signed on for a new X" was wrong for 141 of
        # them, and wrong in a way they would notice: a transfer owner has a
        # counter today. What is true for all three is that they signed with
        # the brand, so that is all the copy claims now.
        'subject': 'the counter at {restaurant}',
        'greeting': 'Hi {first_name},',
        'touches': [
            "You signed on for {d_article} {restaurant} location{d_where}.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            # This used to answer "what's the catch" by naming how Pye earns.
            # Ahmed's call (2026-10-24): the revenue model is not ours to put
            # in a cold email. Raising the catch and then not answering it
            # reads worse than never raising it, so the question goes too and
            # the line says what they keep instead. "Nothing to replace" is
            # about the POS, deliberately not the payment processor, which
            # Pye does want and which we therefore never promise they keep.
            "Taking on a store means a crew learning the counter while the "
            "place finds its rhythm.\n\n"
            "A kiosk takes orders from the first day it's switched on, "
            "without adding a shift. We cover the hardware cost.\n\n"
            "Want me to show how it works with the POS you're using?",

            "You don't change the POS the franchise runs. Pye sits on top of "
            "it, so the menu and reporting stay where they are.\n\n"
            "It fits on a wall, a countertop or free standing. Here's what it "
            "looks like: " + LANDING + "\n\n"
            "Worth ten minutes? You can pick a time here: " + BOOKING + "",

            "I'll leave it here. If the counter ever becomes the bottleneck "
            "at the store, reply and I'll pick it back up.",
        ],
    },
    # Held, not live. Same copy as D because the signal is the same, a
    # franchisee who has signed and not yet opened. What stops it being sent
    # is the vendor clause in Cold Stone's filing, not the wording, so the
    # wording is left alone until Jegil answers whether Pye can be an
    # approved supplier. If the answer is no, this segment is deleted rather
    # than rewritten.
    'CS - Cold Stone': None,
    # Found by searching the POS directory rather than by being on a
    # list. Same situation as E - we can see which POS they run - so it
    # reuses E's copy exactly. Kept as its own sequence only so the new
    # source can be measured against the rest.
    'SO - found by their POS': None,          # filled in below from E

    'G - they pay for their own ordering': {
        # The subject named the ordering vendor and touch 1 only observed
        # that they use it, then changed the subject to the counter. Naming
        # the tool first invites "we have ordering covered", which is the
        # answer we already got from an operator who read a kiosk email as
        # a kiosk pitch. The vendor is a budget signal, not a pain: what
        # makes it a pain is that they bought self-serve for the web and
        # the counter never got it. That argument was sitting in touch 2,
        # where most readers never reach, so it leads now.
        'subject': 'the counter at {restaurant}',
        'greeting': 'Hi {first_name},',
        'touches': [
            # Back to the original observation (Ahmed, 2026-10-26): it is one
            # line, it matches the shape every other sequence opens with, and
            # the subject already moves the subject to the counter, so the
            # body does not have to do that work as well.
            "You take online orders through {pos_vendor} at {restaurant}.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            "Pye gives walk-ins the same self-serve ordering your site gives "
            "them, and it feeds into the POS the same way. We cover the "
            "hardware cost.\n\n"
            "Want me to show how it works alongside {pos_vendor}?",

            "Nothing you run today gets replaced. {pos_vendor} keeps taking "
            "your online orders, and Pye passes counter orders into the POS "
            "you already use.\n\n"
            "It fits on a wall, a countertop or free standing. Here's what it "
            "looks like: " + LANDING + "\n\n"
            "Worth ten minutes? You can pick a time here: " + BOOKING + "",

            "I'll leave it here. If the counter ever becomes the bottleneck, "
            "reply and I'll pick it back up.",
        ],
    },
    'F - they use a delivery marketplace': {
        'subject': 'your {pos_vendor} orders',
        'greeting': 'Hi {first_name},',
        'touches': [
            "You take orders through {pos_vendor} at {restaurant}.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            "The usual reason this gets parked is the changeover. New "
            "hardware, a new system for the crew, a week of things going "
            "wrong at the counter.\n\n"
            "There's none of that here. The kiosk takes orders in front of "
            "whatever POS you already run, and the hardware is on us.\n\n"
            "Want me to show you how it works?",

            "Nothing you run today gets replaced. {pos_vendor} keeps bringing "
            "in the delivery orders, and Pye passes counter orders into the "
            "POS you already use.\n\n"
            "It fits on a wall, a countertop or free standing. Here's what it "
            "looks like: " + LANDING + "\n\n"
            "Worth ten minutes? You can pick a time here: " + BOOKING + "",

            "I'll leave it here. If the walk-in line ever becomes the "
            "bottleneck, reply and I'll pick it back up.",
        ],
    },
    'H - they run several locations': {
        # The biggest segment, and the only live one that names no POS: these
        # operators pass Jegil's rule on location count and their site shows
        # no vendor we can anchor to. The proof line earns its place hardest
        # here, seventeen locations shown to an operator running several.
        'subject': 'the counter at {restaurant}',
        'greeting': 'Hi {first_name},',
        'touches': [
            "You run {restaurant} {h_where}.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            "Adding anything across stores is usually the expensive part. "
            "New hardware in each one, and a manager in every store learning "
            "it.\n\n"
            "We cover the hardware cost, and it runs on the POS your stores "
            "already have, so there's nothing to migrate.\n\n"
            "Want me to show you what it looks like?",

            "You don't replace your POS. Pye runs on top of it, so your menu, "
            "reporting and back office stay where they are, in every "
            "location.\n\n"
            "It fits on a wall, a countertop or free standing. Here's what it "
            "looks like: " + LANDING + "\n\n"
            "Worth ten minutes? You can pick a time here: " + BOOKING + "",

            "I'll leave it here. If the counter ever becomes the bottleneck, "
            "reply and I'll pick it back up.",
        ],
    },
    'E - we can see their POS': {
        # E2 was folded back in here on 2026-10-10. It was the arm that made
        # the same offer without mentioning cash, and it existed only because
        # nobody could settle whether the cash wedge was right. Jegil settled
        # it: asked whether cash was worth saying, he answered "Yes."
        #
        # Pye has no POS of its own. Its kiosk integrates with whichever one
        # the restaurant runs, and it takes cash, notes in and change out.
        # Nothing here asserts anything about another vendor's product except
        # that a CARD-ONLY kiosk takes cards, which is true by definition.
        'subject': 'your {pos_vendor} setup',
        'greeting': 'Hi {first_name},',
        'touches': [
            "You're running {pos_vendor} at {restaurant}.\n\n"
            + OFFER + "\n\n"
            + "{proof}\n\n"
            + CLOSE,

            "The cash part is the bit most kiosks skip. Card only, so anyone "
            "paying cash is back at the counter.\n\n"
            "Pye takes the notes and gives the change at the kiosk itself, "
            "and the sale lands in {pos_vendor} the same as any other. "
            "We cover the hardware cost.\n\n"
            "Want me to show how it sits alongside {pos_vendor}?",

            "You don't replace {pos_vendor}. Pye runs on top of it, so your "
            "menu, reporting and back office stay where they are.\n\n"
            "It fits where you have room: wall, countertop or free standing, "
            "on a curved touchscreen you can colour to match the brand. "
            "Here's what it looks like: " + LANDING + "\n\n"
            "Worth ten minutes? You can pick a time here: " + BOOKING + "",

            "I'll leave it here. If cash at the counter ever becomes the "
            "bottleneck, reply and I'll pick it back up.",
        ],
    },
}



SEQUENCES['CS - Cold Stone'] = SEQUENCES['D - opening a location']
SEQUENCES['SO - found by their POS'] = SEQUENCES['E - we can see their POS']

def _given_names():
    """The gazetteer the rest of the pipeline already uses, for spotting when an
    inbox belongs to a different human than the name on the row."""
    import json
    import os
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     'name_gazetteer.json')
    try:
        g = json.load(open(p, encoding='utf-8'))
        return {x.lower() for x in (g if isinstance(g, list) else g.get('given', []))}
    except Exception:
        return set()


GIVEN = _given_names()


def name_belongs_to_inbox(first, email):
    """False when the address clearly belongs to somebody else.

    The name on a row and the address on a row do not always come from the same
    person. A franchise filing lists Jennifer Deluca with chris@everydaycoffee.net;
    a licence names Amit while the mailbox is kalpesh@. Greeting the wrong human
    by name is worse than not greeting at all, and it is obvious to the reader.

    An opaque address is fine: sjd2602@gmail.com really is Jagadish's, it just
    does not spell his name. Only a *different recognised given name* is a
    conflict, and nicknames are allowed through on a prefix match so Dave still
    answers to David and Jay to Jayashankar.
    """
    fn = (first or '').strip().lower()
    if not fn or '@' not in (email or ''):
        return True
    local = email.split('@')[0].lower()
    flat = re.sub(r'[^a-z]', '', local)
    if fn in flat or (len(fn) > 3 and fn[:4] in flat):
        return True
    for tok in re.split(r'[._\-0-9]+', local):
        if len(tok) > 2 and tok in GIVEN and tok != fn:
            if tok[:3] == fn[:3] or fn[:3] == tok[:3]:
                continue                     # Dave/David, Jay/Jayashankar
            return False
    return True


class Safe(dict):
    """Leaves an unknown field visibly unfilled instead of raising."""
    def __missing__(self, k):
        return '{' + k + '}'


def fill(tmpl, row):
    ctx = Safe(row)
    ctx['city_l'] = (row.get('city') or '').lower()
    ctx['proof'] = proof_for(row)
    ctx['pos_vendor_l'] = (row.get('pos_vendor') or '').lower()
    # Sequence H opens by placing them. The city is the one specific thing we
    # hold for these rows, and 515 of 588 have one. units_seen is deliberately
    # not used here: it is a floor, so "you run three locations" reads as
    # sloppy homework to an operator who runs six.
    city = (row.get('city') or '').strip()
    # "in Stillwater and a few more" left "a few more" hanging off the city,
    # so it read as more towns. Both variants now share one stem and the city
    # is simply appended when we have it.
    ctx['h_where'] = ('across several locations, including %s' % city if city
                      else 'across several locations')

    # Sequence D used to say "a new {restaurant} location", which is the same
    # sentence for all 282 of them. 220 carry the state the franchise filing
    # named, and it was sitting unused on the row. "a new Dunkin' in Virginia"
    # is a thing we found out; "a new Dunkin' location" is a thing they knew.
    #
    # Spelled out, because "a new Dunkin' in VA" reads like a database record.
    #
    # Where the filing gave no state the clause falls back to " location"
    # rather than disappearing. Dropping it entirely left 62 of the 282 rows
    # reading "You signed on for a new Cold Stone Creamery.", which says they
    # bought the brand. The state is the thing we withhold when we don't know
    # it; the word "location" is not a guess, it is what the sentence is about.
    # The fallback used to be ' location', because "You signed on for a new
    # Cold Stone Creamery." read as buying the brand. The opener is now
    # "signed on WITH", which already reads as a franchise agreement, and
    # ' location' turned it into "signed on with Cold Stone Creamery
    # location". With nothing appended the sentence is correct either way.
    st = (row.get('state') or '').strip().upper()
    ctx['d_where'] = ' in %s' % STATE_NAMES[st] if st in STATE_NAMES else ''

    # Sequence A touch 2 only. Empty where we do not hold a state, or hold one
    # whose minimum is too low to help the argument, and the paragraph then
    # reads perfectly well without it. Never guessed: a wage figure aimed at
    # the wrong state is worse than no figure, because an operator knows
    # exactly what they pay.
    w = MIN_WAGE.get(st)
    ctx['wage_line'] = ('' if not w else
                        'One counter shift at %s runs about $%s a month '
                        'before payroll tax. ' % (w[2], '{:,}'.format(w[1])))
    name = (NAME_OVERRIDES.get(_host(row.get('website')))
            or NAME_OVERRIDES.get((row.get('domain') or '').lower()))
    ctx['restaurant'] = name or display_name(row.get('restaurant')) or 'your store'
    # Sequence H says "you run X across several locations", so a location
    # suffix in the name contradicts the sentence: "Glory Days Pizza -
    # Hunters Ridge". Drop everything after ' - ', ' | ', ' @ ' or '('.
    # Applied to every sequence since 2026-10-10, not just H. A branch suffix
    # reads just as oddly in "You're running Square at Macrina Bakery -
    # Belltown." as it did in the H sentence this used to guard.
    if not name:
        ctx['restaurant'] = tidy_name(ctx['restaurant'], row.get('city'))
    # "for a Angry Crab Shack location" reads as a typo in the first line of
    # a cold email. Decided on the written name, not on pronunciation: these
    # are brand names, and a reader checking the article is reading the
    # letters in front of them.
    ctx['d_article'] = ('an' if ctx['restaurant'][:1].upper() in 'AEIOU'
                        else 'a')
    return tmpl.format_map(ctx)


def render(row):
    seq = SEQUENCES.get(row.get('sequence', ''))
    if not seq:
        return {}
    named = (bool((row.get('first_name') or '').strip())
             and row.get('email_type') != 'role'
             and name_belongs_to_inbox(row.get('first_name'), row.get('email')))
    out = {'copy_variant': 'named' if named else 'no-name',
           'touch1_subject': fill(seq['subject'], row)}
    for i, body in enumerate(seq['touches'], 1):
        if isinstance(body, dict):
            # a touch with a multi-location and a single-location version.
            # units_seen is a floor, so anything we have not proven to be
            # multi-site gets the single version. Being wrong the other way
            # means telling a one-cafe owner about their dashboards.
            try:
                multi = int(row.get('units_seen') or 0) >= 3
            except ValueError:
                multi = False
            body = body['multi' if multi else 'single']
        text = fill(body, row)
        if i == 1:
            text = ((fill(seq['greeting'], row) if named else GREETING_NO_NAME)
                    + '\n\n' + text)
        out['touch{}_body'.format(i)] = text + SIGNOFF + FOOTER
    return out


# Single braces are OURS and must all be gone by now. Double braces are
# Instantly's and are supposed to survive: {{sendingAccountFirstName}} is
# resolved per sending mailbox at send time, so finding one here is correct,
# not a hole. The first pattern matched the inner half of it and reported
# every row as broken (2026-10-10).
_HOLE = re.compile(r'(?<!\{)\{(\w+)\}(?!\})')


def unfilled(row):
    """Any merge field that did not resolve, so it can be caught before sending."""
    holes = set()
    for k, v in row.items():
        if k.startswith('touch'):
            holes.update(_HOLE.findall(v or ''))
    return ';'.join(sorted(holes))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('infile')
    ap.add_argument('-o', '--out', default='master_with_copy.csv')
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.infile, encoding='utf-8-sig')))
    extra = ['copy_variant', 'touch1_subject', 'touch1_body', 'touch2_body',
             'touch3_body', 'touch4_body', 'merge_field_problem']
    n_copy = 0
    for r in rows:
        for k in extra:
            r.setdefault(k, '')
        c = render(r)
        if c:
            r.update(c)
            r['merge_field_problem'] = unfilled(r)
            n_copy += 1

    fields = list(rows[0].keys())
    for k in extra:
        if k not in fields:
            fields.append(k)
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    named = sum(1 for r in rows if r.get('copy_variant') == 'named')
    noname = sum(1 for r in rows if r.get('copy_variant') == 'no-name')
    broken = [r for r in rows if r.get('merge_field_problem')]
    print('{} rows, {} carry rendered copy'.format(len(rows), n_copy))
    print('  named variant    {}'.format(named))
    print('  no-name variant  {}'.format(noname))
    print('  merge-field problems: {}'.format(len(broken)))
    for r in broken[:5]:
        print('    {} -> {}'.format(r['email'], r['merge_field_problem']))
    print('\n-> {}'.format(a.out))


if __name__ == '__main__':
    main()
