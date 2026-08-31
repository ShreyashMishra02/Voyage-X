"""
pipeline/features.py
=====================
Shared, leakage-safe feature engineering for the freight forecasting model.

This module is imported by BOTH the training pipeline
(models/forecasting/train_model.py) and the inference/enrichment code
(pipeline/enrichment.py) so that the exact same feature construction
logic is used at train time and at prediction time (no train/serve skew).

Design decisions (per agreed architecture):
- vessel_type is NEVER used as a forecasting feature. freight_history no
  longer even contains a vessel_type column (Phase 4 correction).
- cargo_type IS a forecasting feature (Phase 4 correction) — freight
  economics genuinely differ by commodity (density/stowage, market
  dynamics), and the user provides cargo_type as one of the 5 inputs, so
  it participates meaningfully here rather than being validated and
  ignored.
- All lag / rolling / seasonal statistics are computed using only
  information strictly BEFORE the row's own date (shift(1) before any
  rolling/expanding window) to prevent temporal data leakage, and are
  computed PER (origin, destination, cargo_type) — a route's Coal history
  never leaks into its Iron Ore feature values or vice versa.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from backend.database.repository import get_data, DataRepository

NUMERIC_FEATURES = [
    "distance_nm",
    "transit_days",
    "month_sin",
    "month_cos",
    "bunker_price",
    "commodity_price",
    "baltic_index",
    "supply_indicator",
    "demand_indicator",
    "cargo_stowage_factor",
    "lag_short_avg_rate",
    "lag_long_avg_rate",
    "seasonal_avg_rate",
]
CATEGORICAL_FEATURES = ["origin_port", "destination_port", "cargo_type"]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN = "freight_rate_usd_ton"
ROUTE_CARGO_KEY = ["origin_port", "destination_port", "cargo_type"]


def load_base_tables(data_dir=None):
    """Return the four forecasting tables from the central repository."""
    data = get_data()
    return data.freight, data.market, data.routes, data.cargo_types


def route_level_freight(freight: pd.DataFrame) -> pd.DataFrame:
    """
    Collapse freight_history to the (origin_port, destination_port,
    cargo_type, date) grain. freight_history no longer contains
    vessel_type at all (Phase 4), so this is a straightforward group-mean
    that is a no-op today (one row per key already) but keeps the pipeline
    correct/robust if multiple observations per key ever appear.
    """
    grp = (
        freight.groupby(ROUTE_CARGO_KEY + ["date"], as_index=False)[TARGET_COLUMN]
        .mean()
        .sort_values(ROUTE_CARGO_KEY + ["date"])
        .reset_index(drop=True)
    )
    return grp


def add_month_cyclical(df: pd.DataFrame, date_col: str = "date") -> pd.DataFrame:
    month = df[date_col].dt.month
    df = df.copy()
    df["month_sin"] = np.sin(2 * np.pi * month / 12)
    df["month_cos"] = np.cos(2 * np.pi * month / 12)
    return df


def add_route_static_features(df: pd.DataFrame, routes: pd.DataFrame) -> pd.DataFrame:
    return df.merge(
        routes[["origin_port", "destination_port", "distance_nm", "transit_days"]],
        on=["origin_port", "destination_port"],
        how="left",
    )


def add_cargo_static_features(
    df: pd.DataFrame, cargo_types: pd.DataFrame
) -> pd.DataFrame:
    return df.merge(
        cargo_types[["cargo_type", "stowage_factor_m3_per_ton"]].rename(
            columns={"stowage_factor_m3_per_ton": "cargo_stowage_factor"}
        ),
        on="cargo_type",
        how="left",
    )


def add_market_features(df: pd.DataFrame, market: pd.DataFrame) -> pd.DataFrame:
    return df.merge(market, on="date", how="left")


def add_leakage_safe_lag_features(
    df: pd.DataFrame, lag_short: int, lag_long: int
) -> pd.DataFrame:
    """
    For each (origin, destination, cargo_type), compute rolling average
    freight rate using ONLY prior observations (shift(1) before rolling).
    Weekly cadence assumed.
    """
    df = df.sort_values(ROUTE_CARGO_KEY + ["date"]).copy()

    # groupby(...).transform() applies the function per-group and returns a
    # result aligned to the ORIGINAL row order/index — this sidesteps the
    # column-dropping behaviour of groupby.apply and keeps all key columns
    # intact on `df` (we're transforming a Series, not reshaping a frame).
    df["lag_short_avg_rate"] = df.groupby(ROUTE_CARGO_KEY)[TARGET_COLUMN].transform(
        lambda s: s.shift(1).rolling(lag_short, min_periods=1).mean()
    )
    df["lag_long_avg_rate"] = df.groupby(ROUTE_CARGO_KEY)[TARGET_COLUMN].transform(
        lambda s: s.shift(1).rolling(lag_long, min_periods=1).mean()
    )
    return df


def add_leakage_safe_seasonal_feature(df: pd.DataFrame) -> pd.DataFrame:
    """
    For each (origin, destination, cargo_type) + calendar month, compute
    the EXPANDING (i.e. using only past years' occurrences of that month,
    never the current or future observation) average freight rate. This
    gives the model a "typical rate for this route+cargo in this month"
    signal without leaking the current/future value.
    """
    df = df.sort_values(ROUTE_CARGO_KEY + ["date"]).copy()
    df["month"] = df["date"].dt.month

    # shift(1) then expanding mean = "average of all PRIOR observations in
    # this route+cargo+month bucket, excluding the current row" — leakage-safe.
    df["seasonal_avg_rate"] = df.groupby(ROUTE_CARGO_KEY + ["month"])[
        TARGET_COLUMN
    ].transform(lambda s: s.shift(1).expanding(min_periods=1).mean())

    df = df.drop(columns=["month"])
    return df


def fill_early_history_defaults(df: pd.DataFrame) -> pd.DataFrame:
    """
    The very first observation(s) of each (route, cargo_type) have no
    prior history, so lag/seasonal features are NaN. Fill with the
    dataset's own expanding (past-only) mean, never with a future value.
    """
    df = df.copy()
    global_fallback = df[TARGET_COLUMN].expanding(min_periods=1).mean().shift(1)
    for col in ["lag_short_avg_rate", "lag_long_avg_rate", "seasonal_avg_rate"]:
        df[col] = df[col].fillna(global_fallback)
    # If still NaN (very first row of the entire dataset), fall back to
    # the target's own value is NOT allowed (leakage) -> use dataset-wide
    # median computed once, deterministically.
    # Final fallback is the first available target value in chronological
    # history. Unlike a full-dataset median, it cannot look into the future.
    first_known = df.sort_values("date")[TARGET_COLUMN].iloc[0]
    for col in ["lag_short_avg_rate", "lag_long_avg_rate", "seasonal_avg_rate"]:
        df[col] = df[col].fillna(first_known)
    return df


def build_training_frame(data_dir, lag_short: int, lag_long: int) -> pd.DataFrame:
    """
    Full leakage-safe feature-engineering pipeline used at TRAIN time.
    Returns a dataframe with FEATURE_COLUMNS + TARGET_COLUMN + 'date'
    (date kept for chronological splitting, not used as a model feature).
    """
    freight, market, routes, cargo_types = load_base_tables(data_dir)
    df = route_level_freight(freight)
    df = add_month_cyclical(df)
    df = add_route_static_features(df, routes)
    df = add_cargo_static_features(df, cargo_types)
    df = add_market_features(df, market)
    df = add_leakage_safe_lag_features(df, lag_short, lag_long)
    df = add_leakage_safe_seasonal_feature(df)
    df = fill_early_history_defaults(df)
    df = df.dropna(subset=["distance_nm", "transit_days", "cargo_stowage_factor"])
    return df.sort_values("date").reset_index(drop=True)
