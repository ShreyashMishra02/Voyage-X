"""
pipeline/enrichment.py
========================
Turns the user's 5 inputs into the full feature record(s) the forecasting
model needs — one record per candidate charter month within the shipping
window (clipped to the model's ~90 day forecast horizon).

No user-provided row is assumed to exist in freight_history. Instead we
aggregate relevant historical observations (route + cargo_type specific
where possible, with deterministic, documented fallbacks when a
route/cargo/period has sparse or no history). Nothing here is randomly
selected.

PHASE 4 CORRECTIONS in this module:
  - cargo_type now genuinely drives which historical rows are matched
    (previously it was accepted but unused downstream).
  - Market features (bunker/commodity/baltic/supply/demand) are no
    longer assumed to hold flat at their latest known value all the way
    to a future charter month. Instead we fit a short linear trend over
    the trailing MARKET_TREND_LOOKBACK_DAYS and project it forward to the
    target month — still built entirely from information available as of
    the reference date, never from future data. This is a documented,
    explicit assumption (see _project_market_features docstring), not a
    silent one.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from config import (
    FORECAST_HORIZON_DAYS,
    LAG_SHORT_WEEKS,
    LAG_LONG_WEEKS,
    MARKET_TREND_LOOKBACK_DAYS,
)
from backend.database.repository import get_data, DataRepository
from pipeline.features import route_level_freight, ROUTE_CARGO_KEY
from pipeline.validation import UserRequest

_MARKET_COLUMNS = [
    "bunker_price",
    "commodity_price",
    "baltic_index",
    "supply_indicator",
    "demand_indicator",
]
_INDICATOR_COLUMNS = {"supply_indicator", "demand_indicator"}  # clipped to [0, 1]


def get_candidate_months(
    window_start: pd.Timestamp,
    window_end: pd.Timestamp,
    as_of_date: pd.Timestamp,
    horizon_days: int = FORECAST_HORIZON_DAYS,
):
    """
    Returns a sorted list of month-start Timestamps representing candidate
    charter windows, clipped to [as_of_date, as_of_date + horizon_days].
    """
    horizon_end = as_of_date + pd.Timedelta(days=horizon_days)
    eff_start = max(window_start, as_of_date)
    eff_end = min(window_end, horizon_end)

    if eff_start > eff_end:
        raise ValueError(
            f"Requested shipping window ({window_start.date()} to "
            f"{window_end.date()}) is outside the forecastable horizon "
            f"ending {horizon_end.date()}."
        )

    months = pd.date_range(eff_start.replace(day=1), eff_end, freq="MS")
    if len(months) == 0:
        months = pd.DatetimeIndex([eff_start.replace(day=1)])
    return list(months), (eff_start, eff_end) != (window_start, window_end)


def _route_distance_transit(origin, destination, routes: pd.DataFrame):
    match = routes[
        (routes.origin_port == origin) & (routes.destination_port == destination)
    ]
    if len(match):
        row = match.iloc[0]
        return float(row.distance_nm), float(row.transit_days), "exact_route_match"

    # Deterministic fallback chain (never random):
    same_origin = routes[routes.origin_port == origin]
    if len(same_origin):
        return (
            float(same_origin.distance_nm.mean()),
            float(same_origin.transit_days.mean()),
            "same_origin_average",
        )

    same_dest = routes[routes.destination_port == destination]
    if len(same_dest):
        return (
            float(same_dest.distance_nm.mean()),
            float(same_dest.transit_days.mean()),
            "same_destination_average",
        )

    return (
        float(routes.distance_nm.mean()),
        float(routes.transit_days.mean()),
        "global_average",
    )


def _cargo_stowage_factor(cargo_type: str, cargo_types: pd.DataFrame):
    match = cargo_types[cargo_types.cargo_type == cargo_type]
    if len(match):
        return float(match.iloc[0].stowage_factor_m3_per_ton), "exact_cargo_match"
    # Deterministic fallback: average stowage factor across all known
    # cargo types (never random) — should not normally trigger since
    # cargo_type is validated against cargo_types.csv upstream.
    return float(
        cargo_types.stowage_factor_m3_per_ton.mean()
    ), "global_cargo_average_fallback"


def _matching_history(
    route_freight: pd.DataFrame, origin, destination, cargo_type, as_of_date
):
    """
    Deterministic fallback chain for historical rate history, from most to
    least specific:
      1. exact (origin, destination, cargo_type)
      2. same (origin, cargo_type) — any destination on this trade lane family
      3. same (origin, destination) — any cargo type on this exact route
      4. same cargo_type — any route
      5. all history (any route, any cargo)
    Each tier returns (history_df, source_label). The caller decides how
    much of the tier's data to use (e.g. recent-only for lags).
    """
    base = route_freight[route_freight.date <= as_of_date]

    exact = base[
        (base.origin_port == origin)
        & (base.destination_port == destination)
        & (base.cargo_type == cargo_type)
    ]
    if len(exact):
        return exact.sort_values("date"), "exact_route_cargo_match"

    same_origin_cargo = base[
        (base.origin_port == origin) & (base.cargo_type == cargo_type)
    ]
    if len(same_origin_cargo):
        return same_origin_cargo.sort_values("date"), "same_origin_cargo_match"

    same_route_any_cargo = base[
        (base.origin_port == origin) & (base.destination_port == destination)
    ]
    if len(same_route_any_cargo):
        return same_route_any_cargo.sort_values("date"), "same_route_any_cargo_fallback"

    same_cargo_any_route = base[base.cargo_type == cargo_type]
    if len(same_cargo_any_route):
        return same_cargo_any_route.sort_values("date"), "same_cargo_any_route_fallback"

    return base.sort_values("date"), "global_history_fallback"


def _lag_averages(hist: pd.DataFrame):
    if len(hist) == 0:
        return None, None
    short = hist.tail(LAG_SHORT_WEEKS).freight_rate_usd_ton.mean()
    long = hist.tail(LAG_LONG_WEEKS).freight_rate_usd_ton.mean()
    return float(short), float(long)


def _seasonal_average(hist: pd.DataFrame, target_month: int):
    same_month = hist[hist.date.dt.month == target_month]
    if len(same_month):
        return float(
            same_month.freight_rate_usd_ton.mean()
        ), "matched_history_same_month"
    if len(hist):
        return float(
            hist.freight_rate_usd_ton.mean()
        ), "matched_history_overall_average"
    return None, "no_history_available"


def _project_market_features(
    market: pd.DataFrame,
    as_of_date: pd.Timestamp,
    target_date: pd.Timestamp,
    lookback_days: int = MARKET_TREND_LOOKBACK_DAYS,
) -> dict:
    """
    Explicit, documented handling of "future" market conditions: we do NOT
    assume the market snapshot on as_of_date still holds unchanged on
    target_date (a future charter month). Instead we fit a simple linear
    trend (ordinary least squares, degree 1) on each market column over the
    trailing `lookback_days` up to as_of_date, and extrapolate it to
    target_date. This uses only information available as of as_of_date —
    no future market data is read.

    This is a deliberately simple, transparent assumption (linear
    continuation of the recent trend) appropriate for a ~90 day MVP
    horizon. It is NOT a claim that markets are actually linear; it is
    documented here so the limitation is explicit rather than silent.
    """
    window = market[market.date <= as_of_date].sort_values("date").tail(lookback_days)
    if len(window) < 2:
        latest = market[market.date <= as_of_date].sort_values("date").iloc[-1]
        return {col: float(latest[col]) for col in _MARKET_COLUMNS}

    x = (window.date - window.date.min()).dt.days.values.astype(float)
    days_ahead = (target_date - as_of_date).days
    x_target = x.max() + days_ahead

    projected = {}
    for col in _MARKET_COLUMNS:
        y = window[col].values.astype(float)
        slope, intercept = np.polyfit(x, y, 1)
        value = slope * x_target + intercept
        if col in _INDICATOR_COLUMNS:
            value = float(np.clip(value, 0.0, 1.0))
        else:
            value = float(max(value, 0.01))  # prices/indices can't go non-positive
        projected[col] = value
    return projected


def build_feature_records(
    request: UserRequest, as_of_date: pd.Timestamp, data: DataRepository | None = None
) -> pd.DataFrame:
    """
    Returns a DataFrame with one row per candidate charter month, containing
    every column the forecasting model expects, plus bookkeeping columns
    (forecast_date, *_source) documenting how each value was derived.
    """
    data = data or get_data()
    freight, market, routes, cargo_types = (
        data.freight,
        data.market,
        data.routes,
        data.cargo_types,
    )
    route_freight = route_level_freight(freight)

    candidate_months, window_clipped = get_candidate_months(
        request.window_start, request.window_end, as_of_date
    )

    distance_nm, transit_days, dist_source = _route_distance_transit(
        request.origin_port, request.destination_port, routes
    )
    stowage_factor, stowage_source = _cargo_stowage_factor(
        request.cargo_type, cargo_types
    )

    hist, hist_source = _matching_history(
        route_freight,
        request.origin_port,
        request.destination_port,
        request.cargo_type,
        as_of_date,
    )
    lag_short, lag_long = _lag_averages(hist)
    if lag_short is None:
        # No history at all anywhere (should only happen on a brand-new,
        # empty dataset) — deterministic, documented last resort.
        lag_short = lag_long = float(
            route_freight[
                route_freight.date <= as_of_date
            ].freight_rate_usd_ton.median()
        )

    rows = []
    for month_start in candidate_months:
        seasonal_avg, seasonal_source = _seasonal_average(hist, month_start.month)
        if seasonal_avg is None:
            seasonal_avg = lag_long

        market_features = _project_market_features(market, as_of_date, month_start)

        rows.append(
            {
                "forecast_date": month_start,
                "origin_port": request.origin_port,
                "destination_port": request.destination_port,
                "cargo_type": request.cargo_type,
                "distance_nm": distance_nm,
                "transit_days": transit_days,
                "month_sin": np.sin(2 * np.pi * month_start.month / 12),
                "month_cos": np.cos(2 * np.pi * month_start.month / 12),
                "cargo_stowage_factor": stowage_factor,
                **market_features,
                "lag_short_avg_rate": lag_short,
                "lag_long_avg_rate": lag_long,
                "seasonal_avg_rate": seasonal_avg,
                "_distance_source": dist_source,
                "_stowage_source": stowage_source,
                "_history_match_source": hist_source,
                "_seasonal_source": seasonal_source,
                "_window_clipped_to_horizon": window_clipped,
                "_market_projection_as_of": as_of_date,
                "_market_projection_horizon_days": (month_start - as_of_date).days,
            }
        )

    return pd.DataFrame(rows)
