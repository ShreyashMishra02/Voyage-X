"""VoyageX API — demo-ready freight forecasting and charter optimisation service.

IMPORTANT — MODEL INTEGRATION POINT
------------------------------------------------------------------
generate_series() / forecast_forward() below are a seeded, deterministic
PLACEHOLDER — not the real freight-forecasting model described in the
problem statement (time-series / regression / ML on historical fixture
rates, port congestion, commodity trends, seasonal supply/demand, etc.
across Australia / US / Mozambique / Russia / Indonesia origins into
India's East Coast). They exist purely so every screen in the demo has
believable, internally-consistent numbers to render, and so the numbers
the frontend shows (see assets/js/17-forecast-engine.js, which mirrors
this same math client-side for the no-backend demo mode) line up with
whatever this API returns.

To wire in the real model: replace the body of generate_series() and
forecast_forward() with a call to your trained model / model service
(e.g. load a pickled model, or `await` an internal inference endpoint),
while keeping the same request/response shapes below — every consumer
downstream (the dashboard, charts, cargo/charter tools) already expects
exactly this shape and needs no other change.
"""
from __future__ import annotations

import hashlib
import math
import os
import random
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("DATABASE_PATH", ROOT / "data" / "voyagex.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

BASE_RATE = {"Capesize": 12.4, "Panamax": 16.8, "Supramax": 19.6, "Handysize": 23.1}
CAPACITY = {"Capesize": 170000, "Panamax": 75000, "Supramax": 58000, "Handysize": 35000}

# Sailing distances (nm), approximate, load port -> East Coast India discharge
# port. Covers the five origins named in the problem statement (Australia, the
# US, Mozambique, Russia, Indonesia) against all seven East Coast India ports.
PORT_DISTANCE = {
    "Newcastle, AU": {"Paradip": 4900, "Visakhapatnam": 4650, "Gangavaram": 4700, "Gopalpur": 4820, "Dhamra": 4980, "Sagar–Sandheads": 5150, "Haldia": 5180},
    "Port Hedland, AU": {"Paradip": 5200, "Visakhapatnam": 4950, "Gangavaram": 5000, "Gopalpur": 5120, "Dhamra": 5280, "Sagar–Sandheads": 5450, "Haldia": 5480},
    "Hampton Roads, US": {"Paradip": 9400, "Visakhapatnam": 9250, "Gangavaram": 9280, "Gopalpur": 9380, "Dhamra": 9480, "Sagar–Sandheads": 9600, "Haldia": 9630},
    "Nacala, MZ": {"Paradip": 3800, "Visakhapatnam": 3550, "Gangavaram": 3580, "Gopalpur": 3700, "Dhamra": 3870, "Sagar–Sandheads": 4020, "Haldia": 4050},
    "Vostochny, RU": {"Paradip": 5600, "Visakhapatnam": 5750, "Gangavaram": 5720, "Gopalpur": 5650, "Dhamra": 5580, "Sagar–Sandheads": 5500, "Haldia": 5520},
    "Taboneo, ID": {"Paradip": 2600, "Visakhapatnam": 2850, "Gangavaram": 2820, "Gopalpur": 2680, "Dhamra": 2560, "Sagar–Sandheads": 2450, "Haldia": 2480},
}

# East Coast India discharge-port infrastructure limits — draft, LOA, cargo
# handling rate — the constraints module 3 (Charter Optimisation) checks a
# recommended vessel class against, per the problem statement's part (b).
PORT_INFRA = {
    "Paradip": {"max_draft_m": 18.1, "max_loa_m": 300, "handling_rate_tpd": 45000},
    "Visakhapatnam": {"max_draft_m": 17.6, "max_loa_m": 280, "handling_rate_tpd": 40000},
    "Gangavaram": {"max_draft_m": 20.2, "max_loa_m": 330, "handling_rate_tpd": 55000},
    "Gopalpur": {"max_draft_m": 14.5, "max_loa_m": 230, "handling_rate_tpd": 25000},
    "Dhamra": {"max_draft_m": 18.5, "max_loa_m": 310, "handling_rate_tpd": 50000},
    "Sagar–Sandheads": {"max_draft_m": 9.0, "max_loa_m": 190, "handling_rate_tpd": 12000},
    "Haldia": {"max_draft_m": 8.9, "max_loa_m": 186, "handling_rate_tpd": 15000},
}


def db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialise_database() -> None:
    with db_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS forecast_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                origin TEXT NOT NULL, destination TEXT NOT NULL, cargo TEXT NOT NULL,
                vessel_class TEXT NOT NULL, fuel_change REAL NOT NULL,
                congestion REAL NOT NULL, seasonality INTEGER NOT NULL,
                current_rate REAL NOT NULL, forecast_30d REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS charter_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL, origin TEXT NOT NULL, destination TEXT NOT NULL,
                volume_tonnes REAL NOT NULL, horizon_days INTEGER NOT NULL,
                recommendation TEXT NOT NULL, total_cost_usd REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS contact_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL, name TEXT NOT NULL, email TEXT NOT NULL, message TEXT
            );
            """
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialise_database()
    yield


app = FastAPI(title="VoyageX API", version="1.1.0", lifespan=lifespan)


class ForecastRequest(BaseModel):
    origin: str = Field(min_length=2, max_length=80)
    destination: str = Field(min_length=2, max_length=80)
    cargo: str = Field(min_length=2, max_length=80)
    vessel_class: Literal["Capesize", "Panamax", "Supramax", "Handysize"]
    fuel_change: float = Field(ge=-30, le=60)
    congestion: float = Field(ge=0, le=100)
    seasonality: int = Field(ge=0, le=2)


class DemandRequest(BaseModel):
    cargo: str = Field(min_length=2, max_length=80)
    current: float = Field(gt=0, le=10_000_000)
    volatility: int = Field(ge=0, le=2)
    growth: float = Field(ge=-30, le=30)


class CharterRequest(BaseModel):
    route: str = Field(min_length=5, max_length=180)
    volume: float = Field(gt=0, le=2_000_000)
    horizon: int = Field(ge=1, le=90)


class ContactRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    message: str = Field(default="", max_length=3000)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        if "@" not in value or value.startswith("@") or value.endswith("@"):
            raise ValueError("Enter a valid email address")
        return value.lower().strip()


def stable_random(key: str) -> random.Random:
    seed = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:16], 16)
    return random.Random(seed)


def split_origin(origin: str) -> str:
    return origin.split(",")[0].strip()


# ---------------------------------------------------------------------------
# PLACEHOLDER FORECASTING ENGINE — see module docstring. Replace this function
# pair with the real model; keep the same input/output shapes.
# ---------------------------------------------------------------------------
def generate_series(request: ForecastRequest, days: int = 90) -> tuple[list[float], float]:
    rng = stable_random(f"{request.origin}|{request.destination}|{request.cargo}|{request.vessel_class}")
    base = BASE_RATE[request.vessel_class]
    fuel_factor = request.fuel_change * 0.028
    congestion_factor = request.congestion * 0.018
    seasonal_factor = (request.seasonality - 1) * 0.48
    drift = (fuel_factor + congestion_factor + seasonal_factor) / 90 + rng.uniform(-0.012, 0.018)
    value = base + fuel_factor + congestion_factor + seasonal_factor + rng.uniform(-1.3, 1.3)
    series: list[float] = []
    for day in range(days):
        cycle = math.sin(day / 9.2) * 0.12
        value = max(5.0, value + drift + cycle + rng.uniform(-0.34, 0.34))
        series.append(round(value, 2))
    return series, drift


def forecast_forward(series: list[float], drift: float, congestion: float, days: int = 90) -> tuple[list[dict], float]:
    recent = series[-30:]
    avg = sum(recent) / len(recent)
    x_mean = 14.5
    y_mean = avg
    numerator = sum((index - x_mean) * (value - y_mean) for index, value in enumerate(recent))
    denominator = sum((index - x_mean) ** 2 for index in range(len(recent)))
    slope = numerator / denominator if denominator else 0.0
    daily_change = slope * 0.5 + drift * 0.6 + (congestion / 100) * 0.03 * avg / 30
    value = series[-1]
    forecast: list[dict] = []
    for day in range(1, days + 1):
        value = max(5.0, value + daily_change)
        band = avg * (0.02 + day * 0.0035)
        forecast.append({"day": day, "mean": round(value, 2), "low": round(max(5, value - band), 2), "high": round(value + band, 2)})
    return forecast, round(daily_change * 30 / avg * 100, 2)
# --------------------------- end placeholder engine -------------------------


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "VoyageX API", "mode": "demo-data"}


@app.get("/api/ports")
def ports() -> dict:
    """East Coast India discharge-port infrastructure limits (draft, LOA,
    handling rate) — module 2/3 use this to flag idle-time / mismatch risk
    for a given vessel class, per the problem statement's part (b)."""
    return {"ports": PORT_INFRA}


@app.post("/api/forecast")
def forecast(request: ForecastRequest) -> dict:
    series, drift = generate_series(request)
    curve, slope = forecast_forward(series, drift, request.congestion)
    with db_connection() as conn:
        conn.execute(
            "INSERT INTO forecast_runs (created_at,origin,destination,cargo,vessel_class,fuel_change,congestion,seasonality,current_rate,forecast_30d) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), request.origin, request.destination, request.cargo, request.vessel_class, request.fuel_change, request.congestion, request.seasonality, series[-1], curve[29]["mean"]),
        )
    return {"series": series, "drift_per_day": drift, "forecast": curve, "slope_pct_over_30": slope, "data_mode": "demo"}


@app.post("/api/demand")
def demand(request: DemandRequest) -> dict:
    rng = stable_random(f"demand|{request.cargo}|{request.current}")
    amplitude = (0.03, 0.08, 0.15)[request.volatility]
    value = request.current * (1 - request.growth / 100 * 8)
    history = []
    for month in range(8):
        value = value * (1 + request.growth / 100) + math.sin(month / 6 * math.pi) * request.current * 0.05 + (rng.random() - 0.5) * request.current * amplitude
        history.append(round(max(0, value)))
    history[-1] = round(request.current)
    future, value = [], request.current
    for month in range(1, 7):
        value = value * (1 + request.growth / 100) + math.sin((8 + month) / 6 * math.pi) * request.current * 0.03
        future.append(round(max(0, value)))
    return {"history": history, "future": future, "data_mode": "demo"}


@app.post("/api/charter/optimise")
def optimise_charter(request: CharterRequest) -> dict:
    if " → " not in request.route:
        raise HTTPException(status_code=422, detail="Route must use the Origin → Destination format")
    origin, destination = (part.strip() for part in request.route.split(" → ", 1))
    distance = PORT_DISTANCE.get(origin, {}).get(destination, 4400)
    infra = PORT_INFRA.get(destination)
    rows = []
    for vessel, base in BASE_RATE.items():
        pseudo_request = ForecastRequest(origin=origin, destination=destination, cargo="Bulk cargo", vessel_class=vessel, fuel_change=4, congestion=35, seasonality=1)
        series, drift = generate_series(pseudo_request)
        curve, slope = forecast_forward(series, drift, 35)
        rate = curve[request.horizon - 1]["mean"]
        voyages = math.ceil(request.volume / CAPACITY[vessel])
        transit_days = round(distance / 380) + 2
        port_charges = request.volume * 0.35
        total = rate * request.volume + port_charges + (voyages - 1) * 25000
        # Flag vessel/port mismatch risk (part b: prevent idle time from a
        # vessel too large for the discharge port's draft restriction).
        draft_fit = True
        if infra and vessel in ("Capesize", "Panamax") and infra["max_draft_m"] < 14.0:
            draft_fit = False
        rows.append({"vessel_class": vessel, "rate_at_horizon": round(rate, 2), "transit_days": transit_days, "voyages": voyages, "total_cost": round(total, 2), "slope_pct_over_30": slope, "draft_fit": draft_fit})
    rows.sort(key=lambda row: row["total_cost"])
    fitting = [row for row in rows if row["draft_fit"]] or rows
    primary = next((row for row in fitting if row["vessel_class"] == "Panamax"), fitting[0])
    slope = primary["slope_pct_over_30"]
    if slope >= 6:
        action, percentage = "CHARTER NOW", 100
    elif slope <= -6:
        action, percentage = "WAIT", 0
    else:
        action, percentage = "PARTIAL CHARTER", max(30, min(80, round(50 + slope * 3)))
    best = fitting[0]
    with db_connection() as conn:
        conn.execute(
            "INSERT INTO charter_runs (created_at,origin,destination,volume_tonnes,horizon_days,recommendation,total_cost_usd) VALUES (?,?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), origin, destination, request.volume, request.horizon, action, best["total_cost"]),
        )
    return {"options": rows, "recommendation": {"action": action, "charter_percentage": percentage, "slope_pct_over_30": slope, "best_vessel": best["vessel_class"]}, "data_mode": "demo"}


@app.post("/api/contact", status_code=201)
def contact(request: ContactRequest) -> dict:
    with db_connection() as conn:
        conn.execute("INSERT INTO contact_messages (created_at,name,email,message) VALUES (?,?,?,?)", (datetime.now(timezone.utc).isoformat(), request.name.strip(), request.email, request.message.strip()))
    return {"message": "Thanks — your message has been received."}


@app.get("/api/runs/recent")
def recent_runs() -> dict:
    with db_connection() as conn:
        rows = conn.execute("SELECT created_at, origin, destination, vessel_class, current_rate, forecast_30d FROM forecast_runs ORDER BY id DESC LIMIT 10").fetchall()
    return {"forecasts": [dict(row) for row in rows]}


# Serves assets/ (css/js/images) alongside the API.
app.mount("/assets", StaticFiles(directory=ROOT / "assets"), name="assets")


@app.get("/", include_in_schema=False)
def website() -> FileResponse:
    return FileResponse(ROOT / "index.html")
