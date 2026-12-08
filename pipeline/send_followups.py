"""Send the four approved follow-ups, each at 10:00 in the lead's own time.

The four people who showed real interest were last written to on 27 October.
Ahmed approved these exact words on 2 November and asked for them to land at
10:00 local, which is 20:00 Pakistan time for the Eastern one and 21:00 for
the three in Central. Instantly has no scheduled send, in the API or the
unibox, so the timing is done here: a scheduled task fires this script.

Nothing is composed at run time. The text below is what was approved, word
for word, and the script will not send anything that is not in it.

  python send_followups.py --list
  python send_followups.py manny --dry-run
  python send_followups.py manny --send
  python send_followups.py margies luxe runizee --send

Scheduling (1 Dec 2026): never hold an approved send in a sleeping
background shell. On 25 Nov a reply Mr Gyro's had said yes to was lost that
way when the app closed, and nobody noticed for 7 days. Instead give the
entry a 'send_after' (UTC, 'YYYY-MM-DDTHH:MM') and run

  python send_followups.py --due        # sends what is due, in window, once
  python send_followups.py --pending    # approved but not yet sent

The Windows task "Pye send due replies" runs pipeline/run_due.py (pythonw,
no Claude session) every 15 minutes; log in build/due-runner.log. Never
schedule a send through a Claude scheduled task: on 2 Dec one hit the
Claude usage limit and silently sent nothing.

--due is safe to run that often: the
8-17 local weekday window and the one-send-per-key log still apply, and a
failed POST (network, ACC_UNKNOWN_ERROR) is retried only after reading the
thread back to make sure it did not go through. The daily digest also flags
an interested lead whose last message is newer than ours.
"""
import argparse
import datetime
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instantly_api import api                                # noqa: E402


def api_retry(method, path, body=None, params=None, tries=3, wait=60):
    """api() that survives a dropped connection or Instantly's ACC_UNKNOWN_ERROR.

    On 24 Nov three replies failed with ACC_UNKNOWN_ERROR and one with a DNS
    error after the laptop woke; each went through on a plain retry. Before
    retrying a POST we re-read the thread, so a send that did go through is
    never sent twice.
    """
    import time
    last = None
    for i in range(tries):
        try:
            r = api(method, path, body=body, params=params)
        except Exception as e:                                   # network
            r = {'_status': 0, '_error': {'message': '%s: %s' % (type(e).__name__, e)}}
        err = isinstance(r, dict) and r.get('_error')
        if not err:
            return r
        last = r
        print('  attempt %d failed: %s' % (i + 1, json.dumps(r)[:160]))
        if i + 1 < tries:
            time.sleep(wait)
    return last

LOG = os.path.join(HERE, '..', 'build', 'followups-sent.log')

# reply_to_uuid is the last message in each thread, read from the unibox on
# 2 November. Replying to it keeps the follow-up in the same thread rather
# than starting a new one the lead has no context for.
# Ciaran's photo email, version A (Eclair + Creme Lite Deluxe), words from
# Ahmed 2026-11-19. Photos are Pye's own, from mypyepos.com.
KETTLE2A_TEXT = (
    "Hi Ciaran,\n\n"
    "Sure. Here's the Eclair, our countertop kiosk: "
    "https://mypyepos.com/products/eclair/\n\n"
    "And the Crème Lite Deluxe, our floor stand: "
    "https://mypyepos.com/products/creme-lite-deluxe-3in1-card-cash-only/\n\n"
    "Happy to go over them on a quick call whenever suits you.\n\n"
    "Best,\n"
    "Rodrigo")
# Width per photo: the Lite Deluxe file is only 180px wide, so it is shown
# at its own size; stretched to 240 it looked blurry in the 2026-11-19 test.
_IMG = ('<img src="%s" alt="%s" width="%d" '
        'style="display:block;width:%dpx;max-width:100%%;height:auto;margin:8px 0 14px">')
KETTLE2A_HTML = (
    "Hi Ciaran,<br><br>"
    "Sure. Here's the Eclair, our countertop kiosk: "
    '<a href="https://mypyepos.com/products/eclair/">https://mypyepos.com/products/eclair/</a><br>'
    + _IMG % ('https://mypyepos.com/assets/images/eclair.png', 'Pye Eclair countertop kiosk', 240, 240) +
    "And the Crème Lite Deluxe, our floor stand: "
    '<a href="https://mypyepos.com/products/creme-lite-deluxe-3in1-card-cash-only/">'
    "https://mypyepos.com/products/creme-lite-deluxe-3in1-card-cash-only/</a><br>"
    + _IMG % ('https://mypyepos.com/assets/images/header-cremeLite-deluxe.png',
              'Pye Creme Lite Deluxe floor stand kiosk', 180, 180) +
    "Happy to go over them on a quick call whenever suits you.<br><br>"
    "Best,<br>"
    "Rodrigo")

MESSAGES = {
    'gyros_quote': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': "Adam, Mr Gyro's, HubSpot quote (90-day trial, $250 shipping)",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a23276-16bb-750f-8f81-302fba86da89',
        'cc': 'karl@mypyepos.com',
        'text': ("Hi Adam,\n\n"
                 "Here's your quote for the kiosk at Mr Gyro's:\n"
                 "https://19497497.hs-sites.com/gABHCmVeveQG\n\n"
                 "In short:\n"
                 "- Installation, setup and menu integration are free.\n"
                 "- First 90 days: free trial.\n"
                 "- From March 7, 2027: $378.45 a month ($289.45 kiosk + $89 software), 12-month contract.\n"
                 "- The kiosk takes cash and card, and gives change in bills.\n\n"
                 "You can accept the quote online from the link. We will only charge shipping cost, which will be around $250.\n\n"
                 "Best,\nLittrell"),
    },
    'gyros_call': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': "Adam, Mr Gyro's, confirm 5 PM call",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a23276-16bb-750f-8f81-302fba86da89',
        # cancelled by Ahmed 3 Dec: the scheduled run never sent it; do not send
        'cancelled': True,
        'cc': 'karl@mypyepos.com',
        'text': "Hi Adam,\n\nOur team called yesterday and spoke with Alejandro. We'll call you today at 5 PM.\n\nIf another time works better, just reply here or call us back.\n\nBest,\nLittrell",
    },
    'bump_manny': {
        'to': 'info@mannyandolgas.com',
        'who': "Bobby, Manny & Olga's, trial bump",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your HungerRush setup',
        'reply_to_uuid': '01a1604a-c786-7392-b584-67735bd9bb7f',
        'text': 'Hi Bobby,\n\nJust checking you saw this. Happy to set up the free 90-day trial at whichever store suits you.\n\nBest,\nLittrell',
    },
    'bump_luxe': {
        'to': 'lawonda@luxedaqs.com',
        'who': 'Kay, Luxe Daqs, trial bump',
        'zone': 'US Central',
        'eaccount': 'jegil@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a17de9-a644-78e7-8948-730f1b9b1ffd',
        'text': 'Hi Kay,\n\nChecking you saw my note on the free 90-day trial. Would you like one at Luxe Daqs?\n\nBest,\nJegil',
    },
    'bump_bannthai': {
        'to': 'bannthaiinc@gmail.com',
        'who': 'Bann Thai, trial bump',
        'zone': 'US Central',
        'eaccount': 'littrell@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1f383-95d1-7cde-bfef-ba15649d5780',
        'text': 'Hi there,\n\nJust checking you saw this. The 90-day trial is free, and we handle shipping and setup.\n\nWould you like one?\n\nBest,\nLittrell',
    },
    'bump_starvin': {
        'to': 'starvinmarvinshouse@gmail.com',
        'who': 'Starvin Marvins, trial bump',
        'zone': 'US Pacific',
        'eaccount': 'jegil@trypye.com',
        'subject': "Re: Re: Starvin Marvins's SpotOn setup",
        'reply_to_uuid': '01a1fb05-5538-742c-9a41-b9d565e04211',
        'text': 'Hi,\n\nJust checking you saw this. Would you like to try the kiosk free for 90 days?\n\nBest,\nJegil',
    },
    'bump_falafel': {
        'to': 'falafelcitysf@gmail.com',
        'who': 'Falafel City, trial bump',
        'zone': 'US Pacific',
        'eaccount': 'littrell@getpye.com',
        'subject': 'Re: the counter at Falafel City',
        'reply_to_uuid': '01a183a9-f7c3-7623-bd36-68d22f37575a',
        'text': 'Hi there,\n\nJust checking you saw this. If you let me know which POS you use, I can set up the free 90-day trial.\n\nBest,\nLittrell',
    },
    'bump_runizee': {
        'to': 'runizeelinvestment@gmail.com',
        'who': "Runizee, new Dunkin', trial bump",
        'zone': 'US Central',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your new location',
        'reply_to_uuid': '01a1413e-fbd6-7eb7-9f10-7077699e5f83',
        'text': "Hi there,\n\nQuick check on this. Is your new Dunkin' inside a gas station or similar site? If so, the 90-day trial is free.\n\nBest,\nRodrigo",
    },
    'kettle4': {
        'to': 'ciaran.kettle@gmail.com',
        'who': 'Ciaran, Kettle, Havertown PA, after the 19 Nov call',
        'zone': 'US Eastern',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1f561-264b-72a0-98cb-fb04df7e4579',
        'cc': 'wilson@mypyepos.com',
        'text': "Hi Ciaran,\n\nWe've tried to reach you by phone since your call with Jegil, but haven't been able to connect.\n\nTo make it easy to decide, we can put a kiosk at Kettle free for 90 days: no monthly fee, and shipping and setup on us. It takes orders at the counter when it gets busy, so your team can keep up.\n\nWant me to set it up? Or let me know a good time to call this week.\n\nBest,\nRodrigo",
    },
    'malelani_spring': {
        'to': 'malelanicafe.com@gmail.com',
        'who': 'Dexter, Malelani Cafe, said wait until spring',
        'zone': 'US Eastern',
        'eaccount': 'littrell@trypye.com',
        'subject': 'Re: your SpotOn setup',
        'reply_to_uuid': '01a22df7-ba27-742c-b1bb-3888c9accbd4',
        'text': "Sounds good, Dexter. I'll check back in the spring. Thanks for letting me know.\n\nBest,\nLittrell",
    },
    'trial_gyros2': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': "Mr Gyro's, Indianapolis, said yes to the trial, book setup call",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a20ef5-ff2e-775f-967b-4c658c22baa9',
        'text': "Hi there,\n\nTo set it up and start your free trial, we just need a quick 10-minute call to go over your menu and where the kiosk will sit.\n\nWhat's the best number and time to reach you? Or you can pick a slot here: https://meetings.hubspot.com/jegil\n\nBest,\nLittrell",
    },
    # Free 90-day trial, approved by Jegil 2026-11-23; words edited by Ahmed in the sheet 2026-11-24.
    'trial_gyros': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': "Mr Gyro's, Indianapolis (SkyTab), free 90-day trial",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1cbf7-36e3-7b56-8abe-eca75457c9ad',
        'text': "Hi there,\n\nWe'll put a kiosk at Mr Gyro's with no monthly fee for the first 90 days, and shipping and setup on us. Your menu is already on it: https://pye-kiosk-preview.vercel.app/mr-gyros/\n\nYou decide after you've seen it with your own customers.\n\nWant me to set it up?\n\nBest,\nLittrell",
    },
    'trial_manny': {
        'to': 'info@mannyandolgas.com',
        'who': "Bobby, Manny & Olga's Pizza (HungerRush), free 90-day trial",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your HungerRush setup',
        'reply_to_uuid': '01a1604a-c786-7392-b584-67735bd9bb7f',
        'text': "Hi Bobby,\n\nWe'll put a kiosk in one of your stores with no monthly fee for the first 90 days, and shipping and setup on us. Your menu is already on it: https://pye-kiosk-preview.vercel.app/manny-olgas/\n\nWhich store would you want it in?\n\nBest,\nLittrell",
    },
    'trial_luxe': {
        'to': 'lawonda@luxedaqs.com',
        'who': 'Kay, Luxe Daqs, Angleton TX (SkyTab), free 90-day trial',
        'zone': 'US Central',
        'eaccount': 'jegil@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a17de9-a644-78e7-8948-730f1b9b1ffd',
        'text': "Hi Kay,\n\nWe'd like to put a kiosk at Luxe Daqs with the first 90 days free: no monthly fee, and shipping and setup on us. It takes the counter orders so your crew can stay on the drive-thru window.\n\nWant me to set it up?\n\nBest,\nJegil",
    },
    'trial_malelani': {
        'to': 'malelanicafe.com@gmail.com',
        'who': 'Dexter, Malelani Cafe, Philadelphia (SpotOn), free 90-day trial',
        'zone': 'US Eastern',
        'eaccount': 'littrell@trypye.com',
        'subject': 'Re: your SpotOn setup',
        'reply_to_uuid': '01a1d072-46ae-7104-91ec-7cae94323114',
        'text': 'Hi Dexter,\n\nYou can try a kiosk at Malelani for 90 days with no monthly fee, and shipping and setup on us.\n\nWant me to set it up?\n\nBest,\nLittrell',
    },
    'trial_bannthai': {
        'to': 'bannthaiinc@gmail.com',
        'who': 'Bann Thai, Edwardsville IL (SkyTab), free 90-day trial',
        'zone': 'US Central',
        'eaccount': 'littrell@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1f383-95d1-7cde-bfef-ba15649d5780',
        'text': 'Hi there,\n\nTry a kiosk at Bann Thai for 90 days with no monthly fee, and shipping and setup on us, so you can see how it works with SkyTab and your own customers.\n\nWant me to set it up?\n\nBest,\nLittrell',
    },
    'trial_starvin': {
        'to': 'starvinmarvinshouse@gmail.com',
        'who': 'Starvin Marvins, San Diego (SpotOn), free 90-day trial',
        'zone': 'US Pacific',
        'eaccount': 'jegil@trypye.com',
        'subject': "Re: Re: Starvin Marvins's SpotOn setup",
        'reply_to_uuid': '01a1fb05-5538-742c-9a41-b9d565e04211',
        'text': "Hi,\n\nWe'll put a kiosk at Starvin Marvins with no monthly fee for the first 90 days, and shipping and setup on us.\n\nWant me to set it up?\n\nBest,\nJegil",
    },
    'trial_rebar': {
        'to': 'rebarderek@gmail.com',
        'who': "Derek, Arty's and ReBAR, Las Vegas, trial reminder",
        'zone': 'US Pacific',
        'eaccount': 'rodrigo@pyekiosks.com',
        'subject': 'Re: the counter at reBar',
        'reply_to_uuid': '01a1c690-a33c-73ec-b382-9505589a9744',
        'text': "Hi Derek,\n\nThe best place to see our kiosk is in your own venue, for free.\n\nThe free 90-day trial still stands: a kiosk at Arty's or ReBAR, with shipping and setup on us. Use it on your own and judge it from there.\n\nWant me to set it up?\n\nBest,\nRodrigo",
    },
    'trial_falafel': {
        'to': 'falafelcitysf@gmail.com',
        'who': 'Falafel City, San Francisco, free 90-day trial',
        'zone': 'US Pacific',
        'eaccount': 'littrell@getpye.com',
        'subject': 'Re: the counter at Falafel City',
        'reply_to_uuid': '01a183a9-f7c3-7623-bd36-68d22f37575a',
        'text': "Hi there,\n\nYou can try it first: 90 days with no monthly fee, and shipping and setup on us.\n\nWhich POS do you use at the counter? That's all I need to check it works with yours.\n\nBest,\nLittrell",
    },
    'trial_runizee': {
        'to': 'runizeelinvestment@gmail.com',
        'who': "Runizee, new Dunkin', Alabama, free 90-day trial",
        'zone': 'US Central',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your new location',
        'reply_to_uuid': '01a1413e-fbd6-7eb7-9f10-7077699e5f83',
        'text': "Hi there,\n\nWe can offer you 90 days free: a kiosk in your new Dunkin' with no monthly fee, and shipping and setup on us.\n\nOne thing first: is the store inside a gas station, travel plaza or similar site? Pye can only go into those Dunkin' locations, not standalone stores.\n\nBest,\nRodrigo",
    },
    # juiceland: words edited by Ahmed 2026-11-17 (timing or budget).
    # manny4 / falafel4: Ahmed 2026-11-17, no price quote, plain follow-up;
    # ask Falafel City for their POS. runizee4: Ahmed said go ahead.
    # DRAFTED 2026-11-17, NOT APPROVED YET. Do not --send until Ahmed approves
    # the exact words in chat. JuiceLand said "no immediate need" on 11-13;
    # the other three have had 3+ emails from us with no reply since October.
    'juiceland': {
        'to': 'contact@juiceland.com',
        'who': 'Julia, JuiceLand, Austin TX',
        'zone': 'US Central',
        'eaccount': 'jegil@pyekiosks.com',
        'subject': 'Re: the counter at JuiceLand',
        'reply_to_uuid': '01a1d643-e22a-78a9-b556-d855438b37a2',
        'text': (
            "Thanks for getting back to us, Julia, and no rush at all.\n\n"
            "One quick question though: what's holding it back, the timing "
            "or the budget?\n\n"
            "Jegil"),
    },
    'manny4': {
        'to': 'info@mannyandolgas.com',
        'who': "Bobby, Manny & Olga's Pizza, Silver Spring MD",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: Re: your HungerRush setup',
        'reply_to_uuid': '01a1604a-c786-7392-b584-67735bd9bb7f',
        # 2026-11-17: Ahmed asked to add the rebuilt kiosk page (Jegil's
        # feedback: less text, Pye's real customise screen). Redrafted, not
        # yet approved.
        'text': (
            "Hi Bobby,\n\n"
            "Here is your menu on a Pye kiosk. Tap the screen and try an "
            "order: https://pye-kiosk-preview.vercel.app/manny-olgas/\n\n"
            "If you'd like to see it in person, pick a 10-minute slot here: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Littrell"),
    },
    'falafel4': {
        'to': 'falafelcitysf@gmail.com',
        'who': 'Falafel City, San Francisco',
        'zone': 'US Pacific',
        'eaccount': 'littrell@getpye.com',
        'subject': 'Re: the counter at Falafel City',
        'reply_to_uuid': '01a183a9-f7c3-7623-bd36-68d22f37575a',
        'text': (
            "Hi there,\n\n"
            "Quick one so I can give you real numbers on cost and contract: "
            "which POS do you use at the counter today?\n\n"
            "Or if a call is easier, pick a 10-minute slot here: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Ciaran asked "what's the cost?" 2026-11-19 15:34 UTC. Exact words
    # approved by Ahmed 2026-11-19 after Jegil's edit (floor stand or
    # countertop; ask for a day and time).
    'kettle': {
        'to': 'ciaran.kettle@gmail.com',
        'who': 'Ciaran, Kettle, Havertown PA (SkyTab)',
        'zone': 'US Eastern',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1f471-bc7a-78de-83e9-130f3df57dc8',
        'text': (
            "Hi Ciaran,\n\n"
            "There's no upfront cost, and we cover the kiosk hardware. The "
            "monthly price depends on how many kiosks you need and whether "
            "you'd like a floor stand or countertop.\n\n"
            "Which day and time work best for a quick call? Or you can pick "
            "a time here: https://meetings.hubspot.com/jegil"),
    },
    # Ciaran asked "Can you send me photos" 2026-11-19 17:55 UTC. Exact words
    # approved by Ahmed 2026-11-19 ("okay good"), send 15 minutes later.
    'kettle2': {
        'to': 'ciaran.kettle@gmail.com',
        'who': 'Ciaran, Kettle, Havertown PA (SkyTab)',
        'zone': 'US Eastern',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1f4f2-90c8-7cfb-885f-129f73c842ce',
        'text': KETTLE2A_TEXT,
        'html': KETTLE2A_HTML,
    },
    # Test of kettle2 version A with inline photos, sent to Ahmed's own test
    # address on his request (2026-11-19) to see how it lands. Not a lead.
    'kettle2_test': {
        'to': 'ahmedarkham@gmail.com',
        'who': "Ahmed (test of Ciaran's photo email)",
        'zone': 'US Eastern',
        'eaccount': 'rodrigo@getpye.com',
        'subject': 'Re: the counter at Vohra Test Kitchen',
        'reply_to_uuid': '01a13144-dad6-7024-8262-eee5782f036d',
        'text': KETTLE2A_TEXT,
        'html': KETTLE2A_HTML,
    },
    'kettle2_test2': {
        'to': 'ahmedarkham@gmail.com',
        'who': "Ahmed (test 2: Lite Deluxe photo at native size)",
        'zone': 'US Eastern',
        'eaccount': 'rodrigo@getpye.com',
        'subject': 'Re: the counter at Vohra Test Kitchen',
        'reply_to_uuid': '01a13144-dad6-7024-8262-eee5782f036d',
        'text': KETTLE2A_TEXT,
        'html': KETTLE2A_HTML,
    },
    # Ciaran: "Call me at 2.30" 2026-11-19 19:05 UTC; no number on file.
    # Exact words approved by Ahmed 2026-11-19 ("Haan, abhi bhejo").
    'kettle3': {
        'to': 'ciaran.kettle@gmail.com',
        'who': 'Ciaran, Kettle, Havertown PA (SkyTab)',
        'zone': 'US Eastern',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1f532-d124-7dff-ad73-cd934f206889',
        'text': (
            "Hi Ciaran,\n\n"
            "Sounds good. What's the best number to reach you at 2:30?\n\n"
            "If that time gets tight, you can also pick a slot here: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Rodrigo"),
    },
    'runizee4': {
        'to': 'runizeelinvestment@gmail.com',
        'who': "Runizee, new Dunkin', Alabama",
        'zone': 'US Central',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your new location',
        'reply_to_uuid': '01a1413e-fbd6-7eb7-9f10-7077699e5f83',
        'text': (
            "Hi there,\n\n"
            "Following up on my note about your Dunkin' location. Here is "
            "your menu on a Pye kiosk. Tap the screen and try an order: "
            "https://pye-kiosk-preview.vercel.app/runizee/\n\n"
            "Kiosks pay off fastest in busy spots like gas stations and "
            "travel plazas. If you'd like to talk it through, pick a "
            "10-minute slot here: https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Rodrigo"),
    },
    # Ahmed approved these exact words in chat on 2026-11-19 and said to send
    # (landing page line added by Ahmed later). Bann Thai replied "Sure" to "Want me to show
    # how it sits alongside SkyTab?"
    'bannthai': {
        'to': 'bannthaiinc@gmail.com',
        'who': 'Bann Thai, Edwardsville IL (SkyTab)',
        'zone': 'US Central',
        'eaccount': 'littrell@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1f383-95d1-7cde-bfef-ba15649d5780',
        'text': (
            "Great. Here is what it looks like: "
            "https://lp.mypyepos.com/quick-service-restaurant/\n\n"
            "The quickest way to see it with SkyTab is a 15 minute call.\n\n"
            "Pick any time that suits you here: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Or send me a number and a good time, and we'll call you.\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Ahmed approved these exact words in chat on 2026-11-04 and said to send.
    # Dana asked whether we are an approved Baskin-Robbins vendor; we are not.
    'dana': {
        'to': 'danaopus1@gmail.com',
        'who': 'Dana Rakvica, Baskin-Robbins franchisee, Chico CA',
        'zone': 'US Pacific',
        'eaccount': 'jegil@pyekiosks.com',
        'subject': 'Re: the counter at Baskin-Robbins',
        'reply_to_uuid': '01a1a735-3793-7696-9bc2-721329d5a4c4',
        'text': (
            "Hi Dana,\n\n"
            "Thanks for the straight answer. No, we're not an approved "
            "Baskin-Robbins vendor yet.\n\n"
            "Could you point me to the right person or team at Baskin-Robbins "
            "who reviews new technology for franchisees? Or, if there's a "
            "process for getting a vendor approved, just the first step would "
            "help a lot.\n\n"
            "If it's useful to know, Pye sets up the kiosk with no hardware "
            "cost. You can find more here: "
            "https://lp.mypyepos.com/quick-service-restaurant/\n\n"
            "Thanks again, and good luck with the store.\n\n"
            "Best,\n"
            "Jegil"),
    },
    # Ahmed approved these exact words in chat on 2026-11-05 and said to send.
    # Dana said to go through Inspire Brands corporate.
    'dana2': {
        'to': 'danaopus1@gmail.com',
        'who': 'Dana Rakvica, Baskin-Robbins franchisee, Chico CA',
        'zone': 'US Pacific',
        'eaccount': 'jegil@pyekiosks.com',
        'subject': 'Re: the counter at Baskin-Robbins',
        'reply_to_uuid': '01a1a832-6679-743f-886b-b29ffaed106a',
        'text': (
            "Hi Dana,\n\n"
            "Thanks for pointing me in the right direction. We actually have "
            "an ongoing relationship with Inspire Brands’ technology "
            "leadership team, and another meeting is scheduled for "
            "December.\n\n"
            "Hopefully we’ll have the chance to work together once "
            "we’re through the approval process.\n\n"
            "Thanks again, and good luck with the store.\n\n"
            "Best,\n"
            "Jegil"),
    },
    # Ahmed approved these exact words in chat on 2026-11-06 and said to send.
    # Derek asked whether we work with SmartTab or Toast.
    'rebar': {
        'to': 'rebarderek@gmail.com',
        'who': "Derek Stonebarger, reBar / Arty's / BARTER / Davy's, Las Vegas",
        'zone': 'US Pacific',
        'eaccount': 'rodrigo@pyekiosks.com',
        'subject': 'Re: the counter at reBar',
        'reply_to_uuid': '01a1acc0-3831-7acd-9293-c113468f9006',
        'text': (
            "Hi Derek,\n\n"
            "Yes, we work with both SmartTab and Toast. Pye runs on top of "
            "your POS, so kiosk orders land in it like any other ticket, and "
            "there's no upfront hardware cost.\n\n"
            "Happy to walk you through how it would work across your venues. "
            "Fifteen minutes is enough, and you can pick a time here: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Rodrigo"),
    },
    # Ahmed approved both in chat on 2026-11-12 and said send, scheduled for
    # 10:00 in the lead's time. Shortened from Jegil's drafts.
    # Approved word for word by Ahmed on 2026-11-16, after the SDR calls
    # (Kay no answer, Mr. Gyro's no answer, Derek voicemail). No mention of
    # the calls, on Ahmed's instruction.
    'luxe4': {
        'to': 'lawonda@luxedaqs.com',
        'who': 'Kay Williams, Luxe Daqs, Angleton TX',
        'zone': 'US Central',
        'eaccount': 'jegil@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a17de9-a644-78e7-8948-730f1b9b1ffd',
        'text': (
            "Hi Kay,\n\n"
            "Following up on your question about SkyTab. Pye runs right on "
            "top of your SkyTab, so your menu, prices and reports stay "
            "exactly where they are.\n\n"
            "Worth 15 minutes this week? You can pick a time here: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,"
        ),
    },
    'mrgyros5': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': 'Mr. Gyros, Indianapolis (SkyTab)',
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1cbf7-36e3-7b56-8abe-eca75457c9ad',
        'text': (
            "Hi there,\n\n"
            "Circling back on your questions about the monthly cost and card "
            "fees. Happy to walk you through the full numbers in a quick "
            "call, whenever suits you.\n\n"
            "Here is your menu on a Pye kiosk, running on SkyTab: "
            "https://pye-kiosk-preview.vercel.app/mr-gyros/\n\n"
            "You can pick a time here: https://meetings.hubspot.com/jegil\n\n"
            "Best,"
        ),
    },
    'rebar4': {
        'to': 'rebarderek@gmail.com',
        'who': "Derek Stonebarger, reBar / Arty's / BARTER / Davy's, Las Vegas",
        'zone': 'US Pacific',
        'eaccount': 'rodrigo@pyekiosks.com',
        'subject': 'Re: the counter at reBar',
        'reply_to_uuid': '01a1c690-a33c-73ec-b382-9505589a9744',
        'text': (
            "Hi Derek,\n\n"
            "Checking in on the 90-day trial for Arty's. Shipping and install "
            "are covered.\n\n"
            "Does a 15-minute call this week work? "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,"
        ),
    },
    'mrgyros4': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': 'Mr. Gyros, Indianapolis (SkyTab)',
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1cbf7-36e3-7b56-8abe-eca75457c9ad',
        'text': (
            "Hi there,\n\n"
            "Understood, margins are tight everywhere right now.\n\n"
            "The kiosk is meant to pay for itself through bigger orders and "
            "fewer hours on the register, but only if the number works for "
            "you. What monthly price would make it worth a look? If there's "
            "a way to get there, I'll find it.\n\n"
            "Best,\n"
            "Littrell"),
    },
    'malelani': {
        'to': 'malelanicafe.com@gmail.com',
        'who': 'Dexter, Malelani Cafe, Philadelphia (SpotOn)',
        'zone': 'US Eastern',
        'eaccount': 'littrell@trypye.com',
        'subject': 'Re: your SpotOn setup',
        'reply_to_uuid': '01a1cc5a-790b-761f-8b9b-910473c91a94',
        'text': (
            "Hi Dexter,\n\n"
            "Rough number: $179/month, $0 upfront. That covers the kiosk, "
            "which takes cash and card, and the software.\n\n"
            "It's just the monthly fee. You keep SpotOn and your current "
            "processing rates.\n\n"
            "If that's in range, a 10-minute demo shows the rest: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Dexter replied 2026-11-12 15:48 UTC: "Dont want a kiosk right now but
    # maybe in the future". Approved by Ahmed 2026-11-12.
    'malelani2': {
        'to': 'malelanicafe.com@gmail.com',
        'who': 'Dexter, Malelani Cafe, Philadelphia (SpotOn)',
        'zone': 'US Eastern',
        'eaccount': 'littrell@trypye.com',
        'subject': 'Re: your SpotOn setup',
        'reply_to_uuid': '01a1d072-46ae-7104-91ec-7cae94323114',
        'text': (
            "Thanks Dexter, appreciate the straight answer. Out of curiosity, "
            "what's the main thing holding it off right now: timing, cost, "
            "or something else? Happy to check back in a few months either "
            "way.\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Ahmed approved these exact words in chat on 2026-11-11 and said send.
    # Pricing from Jegil's own reply, tightened. He asked for processing
    # cost and monthly/yearly fees, "all the details".
    'mrgyros3': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': 'Mr. Gyros, Indianapolis (SkyTab)',
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1cbb8-323f-73a5-be02-35054099f83e',
        'text': (
            "Hi there,\n\n"
            "Here's everything.\n\n"
            "Card processing: nothing changes. Kiosk sales run through your "
            "existing Shift4 account at the rates you already pay, subject to "
            "Shift4 confirming it at setup.\n\n"
            "Pricing, three ways:\n"
            "- 24 months: $249/month, $0 upfront\n"
            "- 36 months: $199/month, $0 upfront\n"
            "- Buy outright: $3,800, then $89/month for the software\n\n"
            "The two monthly plans include the kiosk and the software, with "
            "no separate software fee.\n\n"
            "What you get:\n"
            "- Countertop kiosk that takes cash and card, including split "
            "payments\n"
            "- Direct SkyTab integration\n"
            "- Automatic upsells on every order\n"
            "- Remote management and reporting\n"
            "- 24/7 support\n"
            "- Lifetime hardware warranty while your subscription is active\n\n"
            "Taxes, shipping or installation, if any apply, are listed before "
            "you sign.\n\n"
            "If one of these fits, a 15-minute demo is the next step: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Ahmed approved these exact words in chat on 2026-11-11 and said send.
    # He asked to "write the jist of it" after the booking link. No name
    # on file or in his replies, so "Hi there" stays.
    'mrgyros2': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': 'Mr. Gyros, Indianapolis (SkyTab)',
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1cb7d-7447-72e7-aeaa-fab73bf4fc59',
        'text': (
            "Hi there,\n\n"
            "Here's the short version:\n\n"
            "- A self-order kiosk at your counter. Customers order and pay on "
            "it, card or cash, and it gives change.\n"
            "- Orders go straight into SkyTab like any other ticket, so your "
            "menu and reporting stay as they are.\n"
            "- No upfront hardware cost. We make our money on the software "
            "and the card processing.\n"
            "- Photos and details here: "
            "https://lp.mypyepos.com/quick-service-restaurant/\n\n"
            "If it looks like a fit, happy to walk you through the numbers "
            "for your store: https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Ahmed approved these exact words in chat on 2026-11-11 ("good to
    # send"). Replied "Yes I am interested." two minutes after touch 2.
    'mrgyros': {
        'to': 'mrgyrosofindianapolis@gmail.com',
        'who': 'Mr. Gyros, Indianapolis (SkyTab)',
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1cb44-1677-7b40-83da-79bccdf0b6a4',
        'text': (
            "Hi there,\n\n"
            "Great to hear. You can grab fifteen minutes at a time that suits "
            "you here: https://meetings.hubspot.com/jegil\n\n"
            "We'll walk you through how it works with SkyTab and get you set "
            "up.\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Ahmed's own final wording, 2026-11-11. Jegil's offer: free 90-day
    # trial incl. shipping and installation; no live site in Vegas, the
    # closest are in California (Jegil on WhatsApp, relayed by Ahmed).
    'rebar3': {
        'to': 'rebarderek@gmail.com',
        'who': "Derek Stonebarger, reBar / Arty's / BARTER / Davy's, Las Vegas",
        'zone': 'US Pacific',
        'eaccount': 'rodrigo@pyekiosks.com',
        'subject': 'Re: the counter at reBar',
        'reply_to_uuid': '01a1c690-a33c-73ec-b382-9505589a9744',
        'text': (
            "Hi Derek,\n\n"
            "Straight answer: Pye isn't running in Vegas yet. Our closest "
            "live sites are in California.\n\n"
            "So we'd like you to be our first. We'll put a kiosk in Arty's, "
            "or whichever of your places you'd pick, free for 90 days, with "
            "shipping and installation on us.\n\n"
            "If this sounds interesting, book a time with us and we can "
            "start on setting up the free trial: "
            "https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Rodrigo"),
    },
    # Resends of 2026-11-10. Ahmed approved these exact words in chat and
    # said to send. Each replies to the LEAD's own message, because the
    # earlier sends replied to ours and reached only our own mailboxes.
    'runizee3': {
        'to': 'runizeelinvestment@gmail.com',
        'who': "Runizee, new Dunkin', Alabama",
        'zone': 'US Central',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your new location',
        'reply_to_uuid': '01a1413e-fbd6-7eb7-9f10-7077699e5f83',
        'text': (
            "Hi there,\n\n"
            "Quick question on the new Dunkin': is it a standalone store, or "
            "inside a gas station, travel plaza or similar site? That tells "
            "me straight away whether a kiosk makes sense for you.\n\n"
            "Best,\n"
            "Rodrigo"),
    },
    'manny3': {
        'to': 'info@mannyandolgas.com',
        'who': "Bobby, Manny & Olga's Pizza, Silver Spring MD",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: Re: your HungerRush setup',
        'reply_to_uuid': '01a1604a-c786-7392-b584-67735bd9bb7f',
        'text': (
            "Hi Bobby,\n\n"
            "I haven't given you a straight answer on cost, so here it is. "
            "The hardware is free. What it costs after that depends on your "
            "setup, which is why it's a call rather than a guess in an "
            "email.\n\n"
            "Does this seem like something worth exploring?\n\n"
            "Best,\n"
            "Littrell"),
    },
    'luxe3': {
        'to': 'lawonda@luxedaqs.com',
        'who': 'Kay Williams, Luxe Daqs, Angleton TX',
        'zone': 'US Central',
        'eaccount': 'jegil@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a17de9-a644-78e7-8948-730f1b9b1ffd',
        'text': (
            "Hi Kay,\n\n"
            "Your drive-thru and your late hours both need staff at the same "
            "time. The kiosk covers the counter so your crew can stay on the "
            "window, and there's no upfront hardware cost.\n\n"
            "Does this seem like something worth exploring?\n\n"
            "Best,\n"
            "Jegil"),
    },
    'margies3': {
        'to': 'jstehling@mamamargies.com',
        'who': "Jonathan Stehling, Mama Margie's, Schertz TX",
        'zone': 'US Central',
        'eaccount': 'rodrigo@getpye.com',
        'subject': 'Re: your Toast setup',
        'reply_to_uuid': '01a15f94-d9af-71b3-a0cb-789d82b3d7b9',
        'text': (
            "Hi Jonathan,\n\n"
            "I asked whether your kiosks take cash and didn't hear back. "
            "That's the one thing ours does differently: it takes notes and "
            "gives change, so cash customers don't end up back at the "
            "counter.\n\n"
            "If yours doesn't handle cash, a kiosk with no hardware cost "
            "will be a perfect upgrade.\n\n"
            "Best,\n"
            "Rodrigo"),
    },
    'falafel3': {
        'to': 'falafelcitysf@gmail.com',
        'who': 'Falafel City, San Francisco',
        'zone': 'US Pacific',
        'eaccount': 'littrell@getpye.com',
        'subject': 'Re: the counter at Falafel City',
        'reply_to_uuid': '01a183a9-f7c3-7623-bd36-68d22f37575a',
        'text': (
            "Hi there,\n\n"
            "Following up on your question about cost. Card processing is "
            "where we earn, and we'd quote it against what you pay today so "
            "you can compare.\n\n"
            "Fifteen minutes and you'd have real numbers, contract terms "
            "included: https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Ahmed approved these three in chat on 2026-11-10 and said to send.
    # Second round after the 3 Nov follow-ups. Manny gets a close-out only,
    # since he had already had three replies from us without answering.
    'runizee2': {
        'to': 'runizeelinvestment@gmail.com',
        'who': "Runizee, new Dunkin', Alabama",
        'zone': 'US Central',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your new location',
        'reply_to_uuid': '01a1a24b-e402-73d7-9bff-23f0f9e48c10',
        'text': (
            "Hi there,\n\n"
            "Quick question on the new Dunkin': is it a standalone store, or "
            "inside a gas station, travel plaza or similar site? That tells "
            "me straight away whether a kiosk makes sense for you.\n\n"
            "Best,\n"
            "Rodrigo"),
    },
    'luxe2': {
        'to': 'lawonda@luxedaqs.com',
        'who': 'Kay Williams, Luxe Daqs, Angleton TX',
        'zone': 'US Central',
        'eaccount': 'jegil@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a1a24b-191c-7c95-be1b-3d439ff445ce',
        'text': (
            "Hi Kay,\n\n"
            "Checking back in. If fifteen minutes to see the kiosk would help, "
            "you can pick a time here: https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Jegil"),
    },
    'manny2': {
        'to': 'info@mannyandolgas.com',
        'who': "Bobby, Manny & Olga's Pizza, Silver Spring MD",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: Re: your HungerRush setup',
        'reply_to_uuid': '01a1a24a-5e8b-7836-a76d-57fffa9610e2',
        'text': (
            "Hi Bobby,\n\n"
            "I'll leave it here for now. If you'd like to see the kiosk or get "
            "pricing for the store, just reply and I'll set it up.\n\n"
            "Best,\n"
            "Littrell"),
    },
    # Ahmed approved these exact words in chat on 2026-11-10 and said to send.
    # Derek asked where he can see it working in Vegas on SmartTab and Toast.
    'rebar2': {
        'to': 'rebarderek@gmail.com',
        'who': "Derek Stonebarger, reBar / Arty's / BARTER / Davy's, Las Vegas",
        'zone': 'US Pacific',
        'eaccount': 'rodrigo@pyekiosks.com',
        'subject': 'Re: the counter at reBar',
        'reply_to_uuid': '01a1b72c-e963-700e-867c-185c8c09efb6',
        'text': (
            "Hi Derek,\n\n"
            "Pye works with both SmartTab and Toast. You can see how it looks "
            "here: https://lp.mypyepos.com/quick-service-restaurant/\n\n"
            "If it helps, we'd be glad to meet in Vegas and walk you through "
            "it in person. Or, if that's easier, we can show you on a quick "
            "video call first.\n\n"
            "Whichever suits you, just let me know a time that works.\n\n"
            "Best,\n"
            "Rodrigo"),
    },
    # Ahmed approved these exact words in chat on 2026-11-06 and said to send.
    # Owner asked cost per transaction and contracts on 28 Oct; no reply since.
    'falafel': {
        'to': 'falafelcitysf@gmail.com',
        'who': 'Falafel City, San Francisco',
        'zone': 'US Pacific',
        'eaccount': 'littrell@getpye.com',
        'subject': 'Re: the counter at Falafel City',
        'reply_to_uuid': '01a183c5-17bd-798b-a94b-e28d33df60ac',
        'text': (
            "Hi there,\n\n"
            "Following up on your question about cost. Card processing is "
            "where we earn, and we'd quote it against what you pay today so "
            "you can compare.\n\n"
            "Fifteen minutes and you'd have real numbers, contract terms "
            "included: https://meetings.hubspot.com/jegil\n\n"
            "Best,\n"
            "Littrell"),
    },
    'manny': {
        'to': 'info@mannyandolgas.com',
        'who': "Manny & Olga's Pizza, Silver Spring MD",
        'zone': 'US Eastern',
        'eaccount': 'littrell@pyekiosks.com',
        'subject': 'Re: Re: your HungerRush setup',
        'reply_to_uuid': '01a17e25-24ed-755e-9d18-d9d39e65b49a',
        'text': (
            "I haven't given you a straight answer on cost, so here it is. "
            "The hardware is free. What it costs after that depends on your "
            "setup, which is why it's a call rather than a guess in an "
            "email.\n\n"
            "Does this seem like something worth exploring?"),
    },
    'margies': {
        'to': 'jstehling@mamamargies.com',
        'who': "Jonathan Stehling, Mama Margie's, Schertz TX",
        'zone': 'US Central',
        'eaccount': 'rodrigo@getpye.com',
        'subject': 'Re: your Toast setup',
        'reply_to_uuid': '01a17e3d-cb9f-7957-bed0-4a5c58dafa50',
        'text': (
            "Hi Jonathan,\n\n"
            "I asked whether your kiosks take cash and didn't hear back. "
            "That's the one thing ours does differently: it takes notes and "
            "gives change, so cash customers don't end up back at the "
            "counter.\n\n"
            "If yours doesn't handle cash, a kiosk with no hardware cost "
            "will be a perfect upgrade."),
    },
    'luxe': {
        'to': 'lawonda@luxedaqs.com',
        'who': 'Kay Williams, Luxe Daqs, Angleton TX',
        'zone': 'US Central',
        'eaccount': 'jegil@getpye.com',
        'subject': 'Re: your SkyTab setup',
        'reply_to_uuid': '01a17e2d-b006-75f2-a2b7-bb92753e085f',
        'text': (
            "Hi Kay,\n\n"
            "Your drive-thru and your late hours both need staff at the same "
            "time. The kiosk covers the counter so your crew can stay on the "
            "window, and there's no upfront hardware cost.\n\n"
            "Does this seem like something worth exploring?"),
    },
    'runizee': {
        'to': 'runizeelinvestment@gmail.com',
        'who': "Runizee, new Dunkin', Alabama",
        'zone': 'US Central',
        'eaccount': 'rodrigo@trypye.com',
        'subject': 'Re: your new location',
        'reply_to_uuid': '01a17e27-a8a0-784c-be80-020e560307c6',
        'text': (
            "At a Dunkin' most of the day lands in the morning rush. That's "
            "the window where a second place to order actually changes "
            "something, and it's what the kiosk (with no hardware cost) is "
            "there for.\n\n"
            "The Dunkin' at Meadowlands Racetrack runs one through exactly "
            "that window.\n\n"
            "Does this seem like something worth exploring?"),
    },
}


ZONES = {'US Eastern': 'America/New_York', 'US Central': 'America/Chicago',
         'US Mountain': 'America/Denver', 'US Pacific': 'America/Los_Angeles'}


def in_window(m):
    """Weekday, 8:00 to 17:00 in the lead's own time, or no send.

    On 2026-11-07 two scheduled replies fired at 01:25 Pacific because the
    app was closed at 10:00 and the task ran on next launch. A late launch
    must skip, not mail someone in the middle of the night.
    """
    from zoneinfo import ZoneInfo
    tz = ZONES.get(m['zone'])
    if not tz:
        return False, 'unknown zone %r' % m['zone']
    now = datetime.datetime.now(ZoneInfo(tz))
    ok = now.weekday() < 5 and 8 <= now.hour < 17
    return ok, now.strftime('%a %H:%M ') + m['zone']


def already_sent(key):
    """One send per person, whatever happens to the schedule.

    A scheduled task that fires twice, or a retry after a timeout that in
    fact succeeded, would otherwise mail the same person the same words
    again. The log is the record; if it is missing the send is allowed.
    """
    if not os.path.exists(LOG):
        return False
    for line in io.open(LOG, encoding='utf-8'):
        # Only a SENT line counts. A FAILED line used to match here too,
        # which blocked the retry of luxe3 on 2026-11-10.
        parts = line.rstrip('\n').split('\t')
        if len(parts) > 1 and parts[1] == key and 'SENT' in line:
            return True
    return False


def note(key, m, result):
    with io.open(LOG, 'a', encoding='utf-8') as f:
        f.write('%s\t%s\t%s\t%s\t%s\n' % (
            datetime.datetime.now(datetime.timezone.utc).isoformat()[:19],
            key, 'SENT' if result is True else 'FAILED', m['to'],
            '' if result is True else json.dumps(result)[:200]))


def delivered_since(m, since_iso):
    """True if Instantly already shows our reply to this lead after since_iso."""
    r = api_retry('GET', '/api/v2/emails', params={'lead': m['to'], 'limit': 20})
    for x in (r.get('items', []) if isinstance(r, dict) else []):
        if (x.get('ue_type') == 3 and x['timestamp_created'] >= since_iso
                and (x.get('from_address_email') or '').lower() == m['eaccount'].lower()):
            return True
    return False


def send_once(k, m, body):
    """POST the reply, retrying failures, never twice."""
    import time
    start = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    r = None
    for i in range(3):
        if i and delivered_since(m, start):
            print('  an earlier attempt did go through; not sending again.')
            return {}
        try:
            r = api('POST', '/api/v2/emails/reply', body)
        except Exception as e:
            r = {'_status': 0, '_error': {'message': '%s: %s' % (type(e).__name__, e)}}
        if not (isinstance(r, dict) and r.get('_error')):
            return r
        print('  attempt %d failed: %s' % (i + 1, json.dumps(r)[:160]))
        time.sleep(60)
    return r


def due_keys():
    """Approved entries with a send_after time that has passed and no SENT line."""
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M')
    return [k for k, m in MESSAGES.items()
            if m.get('send_after') and not m.get('cancelled') and m['send_after'] <= now and not already_sent(k)]


def pending_keys():
    """Approved entries with a send_after time and no SENT line yet, due or not."""
    return [k for k, m in MESSAGES.items() if m.get('send_after') and not m.get('cancelled') and not already_sent(k)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*', help='manny margies luxe runizee')
    ap.add_argument('--send', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--due', action='store_true',
                    help='send every approved entry whose send_after has passed '
                         '(safe to run every 30 min: window and one-send rules still apply)')
    ap.add_argument('--pending', action='store_true',
                    help='list approved entries not yet sent')
    a = ap.parse_args()

    if a.pending:
        ks = pending_keys()
        for k in ks:
            print('PENDING %-18s %-34s after %s UTC  %s' % (
                k, MESSAGES[k]['to'], MESSAGES[k]['send_after'], in_window(MESSAGES[k])[1]))
        if not ks:
            print('nothing pending')
        return
    if a.due:
        a.names = due_keys()
        a.send = True
        if not a.names:
            print('nothing due')
            return

    if a.list or not a.names:
        for k, m in MESSAGES.items():
            print('%-9s %-28s %-11s sent=%s'
                  % (k, m['to'], m['zone'], already_sent(k)))
        return

    for k in a.names:
        m = MESSAGES.get(k)
        if not m:
            print('unknown: %s' % k)
            continue
        print('=' * 72)
        print('%s  ->  %s' % (k, m['who']))
        print('from %s   subject %r' % (m['eaccount'], m['subject']))
        print()
        print(m['text'])
        print()
        if already_sent(k):
            print('ALREADY SENT, skipping.')
            continue
        if m.get('cancelled'):
            print('CANCELLED by Ahmed, not sending.')
            continue
        ok, local = in_window(m)
        print('lead local time: %s (%s)' % (local, 'ok' if ok else 'OUTSIDE 8-17 weekday'))
        if not a.send or a.dry_run:
            print('(dry run, nothing sent)')
            continue
        if not ok:
            # Not written to the log: already_sent() treats any line with
            # the key as sent, so a skip there would block the real send.
            print('SKIPPED: outside the send window, nothing sent.')
            continue
        # Instantly sends a reply to whoever wrote the message replied to.
        # Replying to one of OUR sends therefore mails ourselves: on
        # 2026-11-10 we found eight follow-ups (3, 7 and 10 Nov) that had
        # gone to our own mailboxes and never reached the lead. Only ever
        # reply to a message the lead sent.
        src = api_retry('GET', '/api/v2/emails/' + m['reply_to_uuid'])
        frm = (src.get('from_address_email') or '').lower() if isinstance(src, dict) else ''
        if not isinstance(src, dict) or src.get('ue_type') != 2 or frm == m['eaccount'].lower():
            print('REFUSED: reply_to_uuid is not a message from the lead '
                  '(from %r, ue_type %r). Nothing sent.'
                  % (frm, src.get('ue_type') if isinstance(src, dict) else src))
            continue
        r = send_once(k, m, {
            'reply_to_uuid': m['reply_to_uuid'],
            'eaccount': m['eaccount'],
            'subject': m['subject'],
            # An entry may carry its own 'html' (e.g. product photos inline,
            # 2026-11-19); 'text' stays the plain version of the same words.
            'body': {'text': m['text'],
                     'html': m.get('html') or m['text'].replace('\n', '<br>')},
            # optional cc, only when Ahmed names the address (1 Dec: Wilson on Ciaran)
            **({'cc_address_email_list': m['cc']} if m.get('cc') else {}),
        })
        bad = isinstance(r, dict) and r.get('_error')
        note(k, m, r if bad else True)
        print('FAILED: %s' % json.dumps(r)[:300] if bad else 'sent.')
        if not bad:
            verify(k, m)


def verify(key, m):
    """Read the thread back and check the reply really went to the lead.

    The API's success says nothing about the recipient: on 3-10 Nov it
    reported success on eight replies that went to our own mailboxes.
    Writes VERIFIED or MISDELIVERED to the log under the same key.
    """
    import time
    for _ in range(4):
        time.sleep(8)
        r = api('GET', '/api/v2/emails', params={'lead': m['to'], 'limit': 20})
        items = r.get('items', []) if isinstance(r, dict) else []
        mine = [x for x in items if x.get('ue_type') == 3
                and (x.get('from_address_email') or '').lower() == m['eaccount'].lower()]
        if mine:
            x = max(mine, key=lambda x: x['timestamp_created'])
            to = (x.get('to_address_email_list') or '').lower()
            ok = to and m['eaccount'].lower() not in to
            with io.open(LOG, 'a', encoding='utf-8') as f:
                f.write('%s\t%s\t%s\tto=%s\n' % (
                    x['timestamp_created'][:19], key,
                    'VERIFIED' if ok else 'MISDELIVERED', to))
            print('%s: delivered to %s' % ('VERIFIED' if ok else 'MISDELIVERED', to))
            return ok
    print('UNVERIFIED: could not read the thread back; check by hand.')
    return None


if __name__ == '__main__':
    main()
