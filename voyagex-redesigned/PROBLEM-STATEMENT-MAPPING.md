# Problem Statement → Feature Mapping

A direct trace from the brief you provided to where it lives in the app,
so nothing gets lost.

## Background / Detailed Description

> "...daily market exploration, leading to reactive decision-making..."

→ Hero section framing ("Forecast freight. Charter with confidence.") and
the new **"Four decisions the model exists to answer"** section (`#pillars`
in `index.html`, styled by `06-aisearch-features-pillars.css`) both frame
the product around moving from reactive daily spot engagement to a
proactive, predictive chartering strategy — the section's own subhead says
so explicitly.

> "...varying supply and demand dynamics from key origins like Australia,
> the US, Mozambique, Russia and Indonesia..."

→ All five origins are represented as load ports throughout: Newcastle &
Port Hedland (Australia), Hampton Roads (US), Nacala (Mozambique),
Vostochny (Russia), Taboneo (Indonesia). See the origin `<select>` in the
Freight Forecast and Charter Optimisation tool pages, the homepage ticker,
the Leaflet ports map, and `backend/main.py`'s `PORT_DISTANCE` table.

> "...determining the most suitable vessel type (Handysize, Supramax,
> Panamax, Capesize)..."

→ All four vessel classes are modelled throughout (`BASE_RATE` /
`CAPACITY` in the forecast engine, the vessel-class selector on every tool
page, the Charter Optimisation results table).

> "...port infrastructure limitations at both origin and destination..."

→ The Ports section (`#ports`) and Leaflet map show draft, LOA and
handling-rate for all seven East Coast India ports (`PORT_INFRA` in
`backend/main.py`; `portStats` in `assets/js/09-ports-stats.js`). The
Charter Optimisation tool's `draft_fit` flag on each vessel option is a
direct, if simplified, implementation of "prevent idle time from a
vessel too large for the discharge port."

> "...East Coast Indian ports, like Paradip, Vizag, Gangavaram, Gopalpur,
> Dhamra, Sagar-Sandheads and Haldia..."

→ Exactly these seven ports, by name, everywhere: ticker, dropdowns, ports
map, port-stats table, chat assistant answers, and the backend's port
tables.

## Expected Solution (a–d)

Each maps to a `.feat-card` in the `#pillars` section, linking straight to
the relevant tool:

| Brief | Section | Tool |
|---|---|---|
| **(a) Optimal Market Entry Timing** — ideal windows for short/mid-term charters | "a. Optimal market entry timing" card | `/forecast` — Freight Forecast page, 30/90-day rate curve with confidence band |
| **(b) Vessel Type Optimization** — recommend vessel class per cargo + port limits | "b. Vessel type optimization" card | `/charter` — Charter Optimisation page, per-vessel cost table with `draft_fit` check |
| **(c) Idle Scenario Management** — forecast low-demand periods, suggest repositioning | "c. Idle scenario management" card | `/demand` — Cargo Demand page, historical + 6-month-forward volume chart |
| **(d) Risk Mitigation** — early warnings on volatility/congestion/disruption | "d. Risk mitigation" card | `#ports` — Ports section + live berth-wait stats, plus the ticker's rate-change alerts |

> "...dashboard interface, allowing logistics managers to input cargo
> details, origin/destination ports, and desired contract duration..."

→ Each of the three tool pages (`/forecast`, `/demand`, `/charter`) is a
form-driven dashboard: origin, destination, cargo, vessel class, and
(on Charter Optimisation) contract horizon in days, submitted to produce
a forecast/recommendation.

## Objective

> "Development of model to facilitate moving from multiple single spot
> contracts... to short term / medium term multiple voyage contracts."

→ The Charter Optimisation tool's recommendation banner (CHARTER NOW /
PARTIAL CHARTER / WAIT, with a charter percentage) is the concrete decision
support for exactly this shift — it's explicitly framed as helping a desk
commit to a charter percentage across a horizon rather than fixing cargo
one spot voyage at a time.

## What is explicitly out of scope here

The real forecasting model (ML/time-series across historical fixtures,
port congestion, commodity trends, seasonal supply/demand) is **not**
built in this pass, per your instruction. See `GUIDE.md` §7 for the exact
two functions to replace when that model is ready.
