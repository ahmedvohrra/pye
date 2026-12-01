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
