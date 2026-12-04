# Pye site drafts: notes

Live (noindex): https://pye-site-drafts.vercel.app/ (Vercel project ahmed-vohras-projects/pye-site-drafts; redeploy with `vercel deploy --prod --yes` in this folder).
Local preview: run `python -m http.server 8791 --bind 127.0.0.1` in `site-drafts/`, open
http://127.0.0.1:8791/ (chooser) or each draft folder.

| Draft | Folder | Lead skill | What it is |
|---|---|---|---|
| A | `a-clean/` | landing-page-generator + copywriting | Clean 2D. Real Margate install photo, one argument, trial form |
| B | `b-3d/` | impeccable (overdrive) | Three.js showroom. Èclair and Crème Lite Deluxe built in code, drag to turn, hotspots |
| C | `c-cash-demo/` | marketing-psychology | Interactive cash checkout demo + "receipt" offer ($0.00 due today) |

All three: primary CTA **Start my free trial** (Ahmed, 2026-11-28), one form, no nav, no phone number.
Featured cash kiosks: **Èclair** and **Crème Lite Deluxe 3-in-1** (Ahmed picked these in this session, 2026-11-28).
To swap a kiosk: A/C change the two `<article>` blocks and image paths; B change `buildDeluxe()` / tab buttons.

## C v2 shipped 2026-12-01 (Jègil picked C for ads)

- Kiosk redrawn as the Èclair (SVG). Bills only, change in bills ($20 for $13 gives $5+$1+$1).
- Headline is the three offers: $0 upfront / Takes cash / Free trial.
- New "How the cash works" section from the ITL NV22 notes. Coin claims removed from A, B, C.
- Both live: old C at /c-cash-demo/, new version at /c2-cash-demo/ (Ahmed: keep both).
- To confirm with Jègil: change comes out of the same bill slot (NV22 pays out through its bezel)?
  Left slit = receipt printer, small window = barcode scanner?
- C2 also has: bills work at any step, Margate install photo as proof after the pain section, sticky trial button on phones, link-preview tags, copy pinned high on laptops.
- Before ads run: wire the form to HubSpot, remove the draft banner, set trial terms.
- Email drafts in docs/drafts/ still say "coins".

## Next round (Ahmed, 2026-11-30, resume Tue 2026-12-01 11am)

No draft chosen yet. Work on all of them:

1. **Kiosk look is wrong** (Jègil). Rebuild kiosks to match mypyepos.com product pages exactly:
   B's 3D models and C's CSS kiosk. Use the real product photos as the reference, side by side.
2. **Offer up front, big**: No upfront cost, Takes cash + gives change, Free trial. All three
   visible in the first screen at headline size, not small print.
3. **Cut claims we cannot back.** Candidates found so far:
   - "+20% order size" (A), copied from the old page
   - "The cash is counted, so less goes missing" (FAQ, all drafts)
   - "We will email you within one business day" (form success)
   - "Two minutes. We confirm the fit." (trial step 1)
   - "Lifetime warranty ... for as long as you subscribe" (my wording, not Pye's)
   - "LED changes in one click", "EMV and contactless" (B hotspots)
   - "Pye asks on every order" (C upsell screen)
   - "A real team when you need help" (A)
4. Tighten copy: short, simple English, no em-dashes.

## Needs Jègil before going live

- Free trial length and terms (placeholder box on every draft).
- "+20% order size" (draft A) is copied from the current QSR page. Keep only if Jègil stands by it.
- Meadowlands line says "a Pye kiosk runs in the Dunkin' at Meadowlands Racetrack", never "Dunkin' uses Pye".
- Margate Dairy Bar photo is Pye's own install photo from mypyepos.com. Confirm OK to feature on the LP.
- POS dropdown lists common POS names only as a form choice, not as integration claims.
- Forms do not submit anywhere yet (HubSpot form to wire in).

## Site issues found (mention, not fixed)

- `lp.mypyepos.com/learn-more/` has injected casino spam links: the site is hacked.
- Dunkin' case study page has leftover template text.
- `mypyepos.com/products/eclair/` embeds the **Crème Mini Countertop** 3D model, not Èclair.
- Product pages share copy across models ("The creme offers barcode scanning" on Èclair; "contertop" typo; "Save floor space... countertop" on the floor Deluxe).
- The QSR LP stats ("of people would visit more often...") came back with no numbers in a text read. Check by eye.

## Assets

`assets/` holds product shots and the Margate install photo, downloaded from mypyepos.com (Pye's own).
`assets/ref/` holds reference images (incl. Pye's Sketchfab thumbnails) and can be deleted.
Pye's Sketchfab account (`pyepos`) has models incl. "Delux-cash"; none are downloadable, so B models the kiosks in code.
`PRODUCT.md` holds the product facts the drafts rely on.

## Jègil's brand image (2026-12-01), saved at assets/ref/pye-brand-ad-from-jegil.jpg

- Pye's real look: near-black to deep plum background, hot magenta accent, white bold sans,
  real Pye logo (stacked-slice mark + "Pye"). Our drafts use teal and a made-up "pye." wordmark.
- Shows the Èclair with a receipt coming out of the **tower** slot. So: tower slot = receipt
  printer, long slit on the left unit = cash (bills in, change out). C2 fixed to match.
- Next: C3 = C2 in Pye's own brand (dark plum + magenta, real logo, real kiosk renders). Need the
  logo file and the kiosk render images from Jègil.

## C2 kiosk = the real Èclair photo (2026-12-01)

- The drawn kiosk is gone. C2 now uses Pye's own Èclair product photo (`assets/eclair-real.webp`,
  cropped from mypyepos.com, transparent background). The live demo screen is mapped onto the
  curved display with a homography and clipped to the traced screen outline
  (`assets/ref/eclair-screen.json`).
- Bills fly into the long slit on the left unit, change comes out of it; receipt prints from the
  tower slot. Positions measured in photo pixels.
- Previous drawn version saved at `assets/ref/c2-drawn-kiosk-backup.html` (not deployed).
- Photo is 676px wide on Pye's site, so it is a little soft on big retina screens. A higher-res
  Èclair render from Jègil would sharpen it with no code change (same framing).

## Jègil's C2 notes, round 3 (2026-12-01)

- Real Pye logo (`assets/pye-logo.png`, from mypyepos.com, 183x68) in the header and on the receipt.
- **Slots were swapped. Correct now:** tower slot under the card reader = cash (bills in, change out);
  long slit on the low left unit = receipt printer. My earlier reading of the brand ad was wrong.
- Demo now opens on a "Start order" screen. A 5-step guide under the kiosk says what to tap and why;
  the button to press pulses; bills only work at step 4.
- Margate Dairy Bar photo removed from C2: Pye no longer offers that model. Draft A still uses it
  (hero photo) and the Èclair product photo also comes from that install's screen; check with Jègil.

## C3 = C2 in Pye's brand (2026-12-01), live at /c3-brand/

- Feedback (via Ahmed): B's fonts and hero are cleaner and consistent; 2D image is blurry; hot pink
  looks better on black. C2 left untouched at /c2-cash-demo/.
- Colors: logo pink #EE008B, near black #0B0B0D, plum #3A0F27 glow (from Jègil's brand ad).
  Bills stay green because they are bills.
- Fonts: Bricolage Grotesque + Manrope (from B). Two fonts only; Courier and Anybody dropped.
- Blur fix: front Èclair photo from mypyepos.com/assets/images/eclair.webp (890x1040, was 611 px).
  Screen quad (160,42)(500,42)(504,669)(138,669); bill slot centre (670,700); receipt slit (174-293, 847).

## Form, claims, QA (2026-12-01, evening)

- Trial form on B, C2, C3 posts to n8n workflow `vRKLQVftXgakvNaw` ("Pye - LP trial form",
  https://vohru-n8n.duckdns.org/webhook/pye-trial). It emails ahmedarkham@gmail.com only, over
  the existing SMTP credential. Allowed origins: pye-site-drafts.vercel.app, lp.mypyepos.com,
  127.0.0.1:8791. Honeypot field `website`. Not in HubSpot yet.
- Unbacked claims cut on all three. Full list and the open design issues: `REVIEW-2026-12-01.md`.
- Chooser shows B, C2, C3 only. A and C are still deployed, just not listed.

## All review fixes done (2026-12-01, late)

- C3: one-line step guide, bigger kiosk screen text, pink only on buttons and "Free trial.",
  proof as one centered band led by "4 Pye kiosks", cash steps as three cards, offer receipt moved
  next to the form (offer section removed), type sizes cut to a small scale, "Pick one" stores,
  privacy line + footer links (mypyepos.com/privacy-policy/), whole kiosk on the first phone screen,
  share card `assets/share-c3.png`.
- Product card photos: `assets/*-pink.webp` are Pye's photos with the blue screen recolored pink.
  Their screens still show the Margate Dairy Bar menu; a clean render from Jègil would fix that.
- B: Pye black/plum/pink, real logo, one accent, 3D screen and lights pink, "4 Pye kiosks" stat,
  same form and privacy fixes.

## C4 = C3 with a real burger (2026-12-01, night)

- Burger photo: Unsplash photo-1599155253646-7989e08c05c1 ("burger with lettuce and tomato"), free
  Unsplash license, background cut out to `assets/burger-real.webp`. C4 is rebuilt from C3 by script;
  after editing C3, copy it again and swap the burger.
- C3/C4: sample restaurant "Corner Grill" replaces "YOUR BRAND"; EN/ES is the menu language switch.
- QA fixes: "Or try the kiosk" is now a real link, kiosk screen titles are not page headings,
  no "$0.00 change" line on exact cash, form says what is wrong, kiosk cards side by side on tablets.

## Before going live: LocaliQ tag (2026-12-02)

Jègil wants his LocaliQ tag on the site and subdomains. Parked until this landing page is final.
It clashed with the Instantly pixel before. Details in docs/TODO.md.

## C5 = C4 + Ahmed's phone review (2026-12-02), live at /c5-final/

- Step bar shows all 5 steps with a progress line and a tip; bills drawn like bills (corner values);
  sticky trial button shows everywhere except the hero and the form.
- Pain visual: two lanes (card-only kiosk vs Pye kiosk) with people icons instead of the chips.
- Case study: impact first (faster service, shorter waits, calmer staff, all from Pye's Dunkin'
  Meadowlands case study), Jennifer Jordan quote, Naked Pizza quote, Pye's own client logo strip
  (from lp.mypyepos.com, Margate left out). Placeholders: real numbers and quote logos from Jègil.
- Cash in 3 simple steps with small looping animations. Kiosk cards: white photo panel on top,
  details below, "Try the ... free" link. Trial heading is "Start your free trial."
- Everything left aligned; sections 88px (56px on phones). Scroll fade-in, hero line stagger,
  reduced-motion respected.
- SEO: title 50 chars, description 145, canonical, og/twitter, LCP image preload, JSON-LD
  (Organization, 2 Products, FAQPage), one h1, all images with alt and size. Draft stays noindex;
  swap canonical/og:url to the real lp URL when it goes live and remove noindex there.
- Spelling: Pye's own site writes "Èclair"; correct French is "Éclair". Kept Pye's spelling; ask Jègil.

## C6 (2026-12-04): Jègil's 3 Dec answers

New folder `c6-jegil/`, built from C5 (C5 untouched). Scripts: scratchpad `c6build.py`, `c6arrow.py`.
- Proof: Pye customer averages from Jègil (15% higher order, 30% faster ordering, 99% accuracy,
  $27,000 labor a year, 90-day payback), with "Averages across Pye customers" under them. He does
  not want Meadowlands numbers shared. Naked Pizza dropped (old customer). Jennifer Jordan quote kept
  with the Dunkin' logo (Meadowlands logo not on Pye's sites). Melao Bakery YouTube video (Pye's own,
  click-to-load, youtube-nocookie) and a link to Instagram @mypyepos. Dunkin' and Hunt Brothers added
  to the logo strip (from mypyepos.com client logos).
- Trial: 60 days, customer pays shipping upfront, subject to approval. "$0 upfront" removed everywhere.
  Only the Éclair is offered. The Deluxe card links "Talk to our team" (mypyepos.com/contact_us); Ahmed 4 Dec:
  do not say it is not in the trial.
- Spelling: Éclair (Jègil confirmed).
- Clean screens: `assets/eclair-front-clean.webp`, `assets/creme-lite-deluxe-clean.webp`. A Corner Grill
  item screen (`assets/ref/screen-item.html`, rendered with headless Chrome) warped onto the screen.
  The floor model has a sample Corner Grill logo on the base below the bill acceptor
  (`assets/ref/base-logo.html`); its foot LED recolored to pink.
- Demo: "Click to try an order" label with a drawn arrow to Start, outside the screen; hides after Start.
- Form: store options now 1 / 2 / 3 / 4 or more (HubSpot's `how_many_locations_`). n8n workflow
  `vRKLQVftXgakvNaw` now also upserts the contact into Jègil's HubSpot (email, first/last name,
  company, `pos`, `how_many_locations_`, `message`), after the email. HubSpot errors do not block the
  visitor's reply. Token sits in n8n credential "HubSpot Pye (contacts write)". Tested 4 Dec, test
  contact archived. Lifecycle and lead status are not touched.
- Still open: install photos from Instagram or YouTube frames need a download (ask first).

## C7 (2026-12-05)
`c7/` from C6. Hero per Ahmed 4 Dec: "Takes Cash. Runs on Your POS. Try Free for 60 Days.", new lede, tagline "Every guest. Every payment. More opportunities to grow." Headline sized so each sentence is one line (desktop 4vw max 3.9rem, phone 2.15rem). Video is now Pye Dunkin Experience (6czcX-l-cuU), Jègil said Melao was not good; other option he sent: YvNDphpIxaI.

## C8 (2026-12-05)
`c8/` from C7. Jègil: "When they get step 4 how will they know to click the bills below?" Cash screen now says "Tap a bill below to pay" in pink, the wallet moved from under the step bar to right under the kiosk, it gets a pink dashed frame and "Tap a bill to pay with cash" label at the cash step, and the page scrolls just enough to show the bills (kiosk screen stays in view at 375 and 1280).
