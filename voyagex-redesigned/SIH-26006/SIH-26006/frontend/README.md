# VoyageX — React

A React (Vite) port of the VoyageX front end: login gate, animated
background, sea-wave animation, hero, cargo cards (3D tilt), and the
Leaflet ports map with live weather — all ported 1:1 in behaviour and
visuals from the original static HTML/CSS/JS build. The page scrollbar
is hidden site-wide (scrolling itself still works normally).

## Run it

```bash
npm install
npm run dev
```

Then open the printed local URL (usually http://localhost:5173).

## Build for production

```bash
npm run build
npm run preview
```

## What changed vs. the original static site

- Every section is now a React component under `src/components/`.
- All 19+ original CSS files are kept as-is under `src/styles/` and
  imported in cascade order from `src/styles/index.css` — the visual
  design is untouched.
- The vanilla JS behaviours were ported to React:
  - `15-login-gate.js` → `LoginGate.jsx` (React state)
  - `08-cargo-tilt.js` → the tilt handlers in `Cargo.jsx`
  - `13-reveal-scroll.js` → the `useReveal` hook
  - `01-utils-toast.js` → `ToastContext.jsx`
  - `09-ports-stats.js` + `23-port-map-weather.js` → `Ports.jsx`
    (uses the `leaflet` npm package directly, same as the original)
  - `16-router.js` → `react-router-dom`'s `HashRouter`, with `/` (home)
    and `/forecast` (the forecast page shell) routes
- A new `19-scrollbar-hide.css` hides the scrollbar everywhere.

## Note on the backend

The FastAPI backend (`backend/` in the original project) is untouched —
this conversion only covers the front end. Point the React app's fetch
calls at that API the same way the original JS did if you wire up the
forecast/demand/charter tools further.
