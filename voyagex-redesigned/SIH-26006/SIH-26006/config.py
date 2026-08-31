"""
config.py — central configuration for the PS-26006 intelligence pipeline.

Keeping all tunable constants (weights, thresholds, assumptions) in one
place makes them easy to review and adjust without hunting through engine
code. Every "magic number" used by the engines should live here.
"""

from pathlib import Path

# ------------------------------------------------------------------
# Paths
# ------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
MODEL_DIR = PROJECT_ROOT / "models" / "forecasting" / "model_artifact"

# ------------------------------------------------------------------
# Forecasting horizon
# ------------------------------------------------------------------
FORECAST_HORIZON_DAYS = 365  # per blueprint Section 6

# ------------------------------------------------------------------
# Optimisation weights (MVP, per latest agreed architecture decision)
# NOTE: these replace the earlier blueprint weights (freight/feasibility/
# risk/congestion/idle/reliability). Cost, transit time, operational risk
# and emissions are now the four optimisation factors.
# ------------------------------------------------------------------
OPTIMISATION_WEIGHTS = {
    "cost": 0.40,
    "transit_time": 0.25,
    "operational_risk": 0.20,
    "emissions": 0.15,
}
assert abs(sum(OPTIMISATION_WEIGHTS.values()) - 1.0) < 1e-9, (
    "optimisation weights must sum to 1.0"
)

TOP_N_RECOMMENDATIONS = 3

# ------------------------------------------------------------------
# Feasibility
# ------------------------------------------------------------------
# Fraction of vessel capacity below which cargo is flagged as an
# under-utilisation soft-warning (not a hard rejection).
MIN_UTILISATION_WARNING = 0.35

# ------------------------------------------------------------------
# Risk classification thresholds (on a normalised 0-1 risk scale)
# ------------------------------------------------------------------
RISK_LOW_MAX = 0.33
RISK_MED_MAX = 0.66
# >= RISK_MED_MAX -> HIGH

# ------------------------------------------------------------------
# Emissions estimation (documented engineering assumption, NOT measured
# data — see README "Emissions methodology" section).
# Approximate main-engine fuel consumption at laden service speed,
# tonnes/day, by vessel class (industry-typical ballpark figures used
# only to produce a relative emissions signal for ranking purposes).
# ------------------------------------------------------------------
FUEL_CONSUMPTION_TPD = {
    "Handysize": 18.0,
    "Supramax": 24.0,
    "Panamax": 30.0,
    "Capesize": 45.0,
}
CO2_EMISSION_FACTOR_T_PER_T_FUEL = 3.114  # IMO standard factor for HFO combustion

# ------------------------------------------------------------------
# Input validation bounds
# ------------------------------------------------------------------
CARGO_QUANTITY_MIN_TONNES = 5_000
CARGO_QUANTITY_MAX_TONNES = 250_000

# ------------------------------------------------------------------
# Enrichment: lookback windows for lag / rolling features (in weeks,
# matching the weekly cadence of freight_history)
# ------------------------------------------------------------------
LAG_SHORT_WEEKS = 4
LAG_LONG_WEEKS = 8

# ------------------------------------------------------------------
# Forward-looking market features (Phase 4 correction): rather than
# silently assuming the market snapshot on the reference date still holds
# for a future month, we project each market feature forward using a
# short linear trend fitted on the trailing window below, and we WIDEN
# the forecast uncertainty the further into the horizon we go. Both are
# documented, deterministic assumptions — see pipeline/enrichment.py and
# models/forecasting/inference.py.
# ------------------------------------------------------------------
MARKET_TREND_LOOKBACK_DAYS = 90
FORECAST_UNCERTAINTY_GROWTH_PER_MONTH = (
    0.15  # +15% uncertainty per month of horizon distance
)

RANDOM_SEED = 42
