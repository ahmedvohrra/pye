# Design

Three candidate visual worlds for the Pye landing page. None is chosen yet; when Ahmed picks one,
this file keeps only that world and its tokens.

## A: Clean 2D (`a-clean/`)
Cool white ground (#F6F8FB), ink navy (#111A2E), Pye LED magenta (#D3187E) as the only action color,
screen cyan (#0E8FB3) as a quiet second. Archivo (112-125 width, 800) display, Figtree body.
Navy full-bleed bands for the cash kiosks and trial form. Light and dark themes.

## B: 3D showroom (`b-3d/`)
Dark showroom (#06090F) with one pool of floor light. The kiosk's own magenta LED (#FF3DA5) and cyan
screen (#3ED0F0) are the only color. Bricolage Grotesque display, Manrope body. Three.js r147:
kiosks modelled in code from product photos, auto-turn, drag to rotate, zoom off, hotspots projected
from real parts, pauses off screen, image fallback without WebGL2.

## C: Cash demo (`c-cash-demo/`)
Teal counter (#0A5366, from the Margate install wall), white thermal paper (#FBFCFC), magenta for
every action, bill green (#7FB58A) for cash. Anybody (wide, 900) display, Onest body, Courier Prime
only on printed paper. Pressed-key buttons. Signature: the CSS Èclair takes a bill and returns change.

## Shared rules
- One CTA everywhere: "Start my free trial". No nav links, no phone number.
- LED glow is allowed only where it depicts a real kiosk LED.
- No em-dashes in copy. Short, plain sentences.
