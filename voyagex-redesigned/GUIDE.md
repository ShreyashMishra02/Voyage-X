# VoyageX — Build Guide

## 1. The intro / splash sequence

New, replacing the old radar-sweep intro:

1. **Login gate** shows first (`#loginGate`, styled in `16-login-gate.css`).
   Any email/password works in demo mode; "Continue as guest" skips straight
   through. `assets/js/15-login-gate.js` handles both paths.
2. The **moment the gate closes**, `closeGate()` calls `startIntro()`
   (`assets/js/02-intro-controller.js`), which plays the splash:
   - Deep-teal gradient + cyan radial glow + dark vignette fade in
     (`.intro-bg`, reusing the same layers as the page background).
   - The **vx-globe mark** — a rotating globe with two dashed orbit rings,
     a latitude grid, and three pulsing route pins connected by drawn-in
     arcs — scales and fades in at centre (`.vx-globe--lg`).
   - A small **ship silhouette** sails across a wave path low in the scene
     (`.intro-ship`, using the shared `#vx-ship-mark` symbol).
   - The **wordmark** ("Voyage**X**" + "Freight intelligence, charted")
     fades up beneath the globe.
   - After ~4.6s (or immediately on "Skip →", or instantly if the visitor
     has `prefers-reduced-motion` set) the whole splash fades out and the
     live site is revealed.
3. A **small, permanent copy of the same globe mark** spins quietly in the
   nav bar, top right (`.nav-globe-badge`, next to the search/theme
   buttons) — present on every page, not just the splash.

Both the large and small globe are the *same* markup: one `<symbol
id="vx-globe-mark">` defined once near the top of `index.html`, referenced
via `<use href="#vx-globe-mark">` at two different sizes. Change the pins,
orbits or colours once and both update.

## 2. The background system

Layered, back to front, in `assets/css/02-background.css`:

1. `.site-bg-gradient` — deep teal radial + linear gradient base.
2. `.site-bg-photo` — the maritime photo (`assets/images/water-bg.jpg`),
   duotone colour-graded to cyan via a `grayscale → sepia → hue-rotate →
   saturate` filter chain, so it reads as part of the palette regardless of
   the source photo's own colours.
3. `.site-bg-glow` — a slow-breathing cyan radial glow (`mix-blend-mode:
   screen`).
4. `.site-bg-shimmer` — a fine diagonal cyan-white shimmer, drifting.
5. `.site-bg-vignette` — dark vignette, focuses the eye toward the centre.
6. `.site-bg-ship` — a very-low-opacity cargo-ship silhouette, slowly
   drifting along an `offset-path` low in the viewport — piercing the
   water, purely atmospheric.
7. `.sea-waves` — the original three-layer wave line-art, recoloured
   cyan/teal, fixed to the bottom of the viewport on every page.

All of it respects `prefers-reduced-motion` (animations disabled, static
fallback shown).

## 3. Glassy cards + thin cyan borders

Rather than restyle every card individually, the whole system runs through
CSS variables:

- `--hull` / `--hull-2` / `--hull-3` (in `00-tokens.css`) are now
  **translucent** teal fills (`rgba(...)`) instead of the old solid navy.
- `--line` / `--line-strong` are thin, translucent **cyan** borders.
- Every card-like selector already reads its background/border from those
  variables — that part needed no per-component edits.
- `18-glass-overrides.css` (loaded last) adds the one thing a CSS variable
  can't carry: `backdrop-filter: blur(...) saturate(...)` on every one of
  those same selectors, so the translucent fills actually read as frosted
  glass over the animated background, plus a subtle cyan inner-glow on
  hover. It also ships an `@supports not (backdrop-filter)` fallback to a
  more opaque, non-blurred fill for older browsers.

## 4. Where every feature from the problem statement landed

See `PROBLEM-STATEMENT-MAPPING.md` for the full breakdown. Short version:
a new **"Four decisions the model exists to answer"** section
(`#pillars`, styled with the existing `.feat-grid`/`.feat-card` classes)
sits right under "How it works" and links each of the four expected-solution
bullets (a–d) straight to the relevant tool (`/forecast`, `/charter`,
`/demand`, `#ports`).

## 5. Port & origin data

All content was updated to match the problem statement's named ports:

- **Discharge (East Coast India):** Paradip, Visakhapatnam (Vizag),
  Gangavaram, Gopalpur, Dhamra, Sagar–Sandheads, Haldia — each with
  distinct, plausible draft/LOA/handling-rate figures reflecting how
  different these ports really are (this variation is the whole point of
  part (b) of the problem statement).
- **Load / origin ports:** Newcastle AU, Port Hedland AU (Australia),
  Hampton Roads US, Nacala MZ (Mozambique), Vostochny RU (Russia), Taboneo
  ID (Indonesia) — covering all five named origins.
- Coordinates for the Leaflet ports map, the port-stats table, dropdown
  options across all three tool pages, the ticker, the command palette, the
  chat assistant's canned answers, and the backend's `PORT_DISTANCE` /
  `PORT_INFRA` tables were all updated together, so the numbers agree
  everywhere.

## 6. JavaScript file map (`assets/js/`, load order)

Classic (non-module) scripts sharing one global scope — order matters.

| # | File | Owns |
|---|------|------|
| 01 | `01-utils-toast.js` | `reduceMotion`, the toast() helper |
| 02 | `02-intro-controller.js` | splash sequence timing (see §1) |
| 03 | `03-ticker.js` | scrolling market ticker |
| 04 | `04-theme.js` | dark/light theme toggle |
| 05 | `05-mobile-menu.js` | hamburger menu |
| 06 | `06-overlays.js` | command palette (⌘K) + auth modal |
| 07 | `07-ai-search.js` | homepage "Ask VoyageX AI" search box |
| 08 | `08-cargo-tilt.js` | 3D tilt effect on cargo cards |
| 09 | `09-ports-stats.js` | port stats table (feeds the Leaflet popups) |
| 10 | `10-pricing-toggle.js` | monthly/annual pricing toggle |
| 11 | `11-faq.js` | FAQ accordion |
| 12 | `12-newsletter.js` | footer newsletter form |
| 13 | `13-reveal-scroll.js` | scroll-triggered fade-ins |
| 14 | `14-charts.js` | Chart.js setup for the dashboard |
| 15 | `15-login-gate.js` | sign-in / guest flow, calls `startIntro()` |
| 16 | `16-router.js` | hash router between pages/tools |
| 17 | `17-forecast-engine.js` | **placeholder model — see §7** |
| 18 | `18-module-forecast.js` | Freight Forecast tool page |
| 19 | `19-module-demand.js` | Cargo Demand tool page |
| 20 | `20-module-charter.js` | Charter Optimisation tool page |
| 21 | `21-cargo-detail-pages.js` | cargo type detail pages |
| 22 | `22-static-pages.js` | static content pages (careers, privacy, etc.) |
| 23 | `23-port-map-weather.js` | Leaflet map + live weather widget |
| 24 | `24-chat-widget.js` | floating "VoyageX AI" chat assistant |

## 7. Where the real model plugs in

**`assets/js/17-forecast-engine.js`** (frontend, no-backend demo mode) and
**`backend/main.py`**'s `generate_series()` / `forecast_forward()`
(if you run the FastAPI backend) are a seeded, deterministic **placeholder**
— not the real time-series/ML forecasting model described in the problem
statement. Both are clearly commented at the top of the file.

To integrate the real model:

- **Frontend-only:** replace the body of `forecastForward()` in
  `17-forecast-engine.js` with a `fetch()` call to your model's API,
  keeping the same `{date, rate}` / `{low, mid, high}` output shape — every
  chart, card and table in `18-20-module-*.js` already consumes exactly
  that shape.
- **Backend:** replace the two placeholder functions in `backend/main.py`
  with a call into your trained model (loaded once at startup, or proxied
  to an internal inference service), keeping the same request/response
  Pydantic models — `/api/forecast`, `/api/demand` and
  `/api/charter/optimise` are the three endpoints that need it.

No other file needs to change either way — the UI is already wired to
whatever those two functions return.
