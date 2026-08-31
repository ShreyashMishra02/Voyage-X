"""
models/forecasting/inference.py
====================================
Loads the trained forecasting pipeline (preprocessing + model, saved as a
single sklearn Pipeline) and produces predictions for enriched feature
records built by pipeline/enrichment.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd

from config import MODEL_DIR, FORECAST_UNCERTAINTY_GROWTH_PER_MONTH
from pipeline.features import NUMERIC_FEATURES, CATEGORICAL_FEATURES


class ForecastingModel:
    def __init__(self, model_dir: Path = MODEL_DIR):
        model_path = model_dir / "best_model.joblib"
        summary_path = model_dir / "training_summary.json"
        if not model_path.exists():
            raise FileNotFoundError(
                f"No trained model found at {model_path}. "
                f"Run `python3 models/forecasting/train_model.py` first."
            )
        self.pipeline = joblib.load(model_path)
        with open(summary_path) as f:
            self.training_summary = json.load(f)
        self.residual_std = self.training_summary.get("forecast_residual_std_usd_per_ton", None)
        self.model_name = self.training_summary.get("selected_model", "unknown")

    def predict(self, feature_df: pd.DataFrame) -> pd.DataFrame:
        """
        feature_df must contain NUMERIC_FEATURES + CATEGORICAL_FEATURES
        columns (extra bookkeeping columns are ignored).

        Returns feature_df with added columns:
          predicted_freight_rate_usd_ton, forecast_uncertainty_std

        Uncertainty widening (Phase 4 correction): a flat residual std from
        backtesting understates how much less certain a forecast further
        into the horizon really is. If the feature frame carries the
        bookkeeping column `_market_projection_horizon_days` (added by
        pipeline/enrichment.py), we inflate the base residual std by
        `FORECAST_UNCERTAINTY_GROWTH_PER_MONTH` for every month of horizon
        distance — a documented, explicit heuristic, not a silent
        flat-uncertainty assumption.
        """
        X = feature_df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
        preds = self.pipeline.predict(X)
        out = feature_df.copy()
        out["predicted_freight_rate_usd_ton"] = preds.round(2)

        base_std = self.residual_std or 0.0
        if "_market_projection_horizon_days" in out.columns and self.residual_std:
            months_ahead = (out["_market_projection_horizon_days"] / 30.0).clip(lower=0)
            growth_factor = 1 + FORECAST_UNCERTAINTY_GROWTH_PER_MONTH * months_ahead
            out["forecast_uncertainty_std"] = (base_std * growth_factor).round(3)
        else:
            out["forecast_uncertainty_std"] = round(base_std, 3) if base_std else None
        return out
