"""
models/forecasting/train_model.py
===================================
Automated training pipeline for the PS-26006 freight-rate forecasting
model.

WHAT THIS SCRIPT DOES (end to end)
-----------------------------------
1. Loads freight_history.csv + market_data.csv + routes.csv
2. Builds a leakage-safe, route-level (NOT vessel_type-level) feature
   frame via pipeline/features.py
3. Splits the data CHRONOLOGICALLY into train / validation / test
   (no random shuffling — this is a time-series forecasting problem)
4. Establishes a naive persistence baseline
5. Trains and tunes several candidate regression models using
   TimeSeriesSplit cross-validation (time-aware, no shuffling)
6. Selects the best model by validation performance
7. Refits the best model on train+validation, evaluates ONCE on the
   held-out chronological test set
8. Saves the trained pipeline (preprocessing + model, as a single
   sklearn Pipeline object) and a JSON training summary

RUN:
    python3 models/forecasting/train_model.py

OUTPUT:
    models/forecasting/model_artifact/best_model.joblib
    models/forecasting/model_artifact/training_summary.json
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, mean_squared_error
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import joblib

from config import DATA_DIR, MODEL_DIR, LAG_SHORT_WEEKS, LAG_LONG_WEEKS, RANDOM_SEED  # noqa: E402
from pipeline.features import (  # noqa: E402
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    TARGET_COLUMN,
    build_training_frame,
)

RNG_SEED = RANDOM_SEED


# ------------------------------------------------------------------
def metrics(y_true, y_pred) -> dict:
    return {
        "MAE": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "RMSE": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 4),
        "MAPE_pct": round(float(mean_absolute_percentage_error(y_true, y_pred)) * 100, 2),
    }


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )


def chronological_split(df: pd.DataFrame, train_frac=0.70, val_frac=0.15):
    n = len(df)
    train_end = int(n * train_frac)
    val_end = int(n * (train_frac + val_frac))
    train = df.iloc[:train_end].reset_index(drop=True)
    val = df.iloc[train_end:val_end].reset_index(drop=True)
    test = df.iloc[val_end:].reset_index(drop=True)
    return train, val, test


def xy(df: pd.DataFrame):
    return df[NUMERIC_FEATURES + CATEGORICAL_FEATURES], df[TARGET_COLUMN]


# ------------------------------------------------------------------
def main():
    print("=" * 70)
    print("PS-26006 Freight Forecasting — Automated Training Pipeline")
    print("=" * 70)

    t0 = time.time()

    # 1. Feature engineering (leakage-safe) --------------------------
    print("\n[1/7] Loading data and building leakage-safe feature frame ...")
    df = build_training_frame(DATA_DIR, LAG_SHORT_WEEKS, LAG_LONG_WEEKS)
    print(f"      -> {len(df)} route-level weekly observations, "
          f"{df['date'].min().date()} to {df['date'].max().date()}")
    assert df.isnull().sum().sum() == 0, "Unexpected nulls after feature engineering"

    # 2. Chronological split ------------------------------------------
    print("\n[2/7] Chronological train/validation/test split (70/15/15) ...")
    train_df, val_df, test_df = chronological_split(df)
    print(f"      train: {len(train_df)} rows ({train_df.date.min().date()} - {train_df.date.max().date()})")
    print(f"      val  : {len(val_df)} rows ({val_df.date.min().date()} - {val_df.date.max().date()})")
    print(f"      test : {len(test_df)} rows ({test_df.date.min().date()} - {test_df.date.max().date()})")

    X_train, y_train = xy(train_df)
    X_val, y_val = xy(val_df)
    X_test, y_test = xy(test_df)
    X_trainval = pd.concat([X_train, X_val], axis=0).reset_index(drop=True)
    y_trainval = pd.concat([y_train, y_val], axis=0).reset_index(drop=True)

    summary = {"data_window": {"start": str(df.date.min().date()), "end": str(df.date.max().date())},
               "split_sizes": {"train": len(train_df), "val": len(val_df), "test": len(test_df)}}

    # 3. Naive persistence baseline ------------------------------------
    print("\n[3/7] Evaluating naive persistence baseline (predict = lag_short_avg_rate) ...")
    baseline_pred = X_test["lag_short_avg_rate"].values
    baseline_metrics = metrics(y_test, baseline_pred)
    print(f"      baseline test metrics: {baseline_metrics}")
    summary["baseline"] = {"description": "predict last 4-week rolling average rate",
                            "test_metrics": baseline_metrics}

    # 4. Candidate models + time-aware hyperparameter search -----------
    print("\n[4/7] Tuning candidate models with TimeSeriesSplit CV on train set ...")
    tscv = TimeSeriesSplit(n_splits=5)

    candidates = {
        "Ridge": (
            Ridge(random_state=RNG_SEED),
            {"model__alpha": np.logspace(-2, 2, 20)},
        ),
        "RandomForest": (
            RandomForestRegressor(random_state=RNG_SEED, n_jobs=-1),
            {
                "model__n_estimators": [100, 200, 300],
                "model__max_depth": [None, 5, 10, 15],
                "model__min_samples_leaf": [1, 2, 4],
            },
        ),
        "GradientBoosting": (
            GradientBoostingRegressor(random_state=RNG_SEED),
            {
                "model__n_estimators": [100, 200, 300],
                "model__max_depth": [2, 3, 4],
                "model__learning_rate": [0.01, 0.05, 0.1],
            },
        ),
    }

    val_results = {}
    fitted_search = {}
    for name, (estimator, param_dist) in candidates.items():
        pipe = Pipeline([("preprocess", build_preprocessor()), ("model", estimator)])
        search = RandomizedSearchCV(
            pipe,
            param_distributions=param_dist,
            n_iter=12,
            cv=tscv,
            scoring="neg_mean_absolute_error",
            random_state=RNG_SEED,
            n_jobs=-1,
        )
        search.fit(X_train, y_train)
        val_pred = search.best_estimator_.predict(X_val)
        val_metrics = metrics(y_val, val_pred)
        val_results[name] = val_metrics
        fitted_search[name] = search
        print(f"      {name:16s} best CV MAE={-search.best_score_:.3f} | "
              f"val MAE={val_metrics['MAE']} RMSE={val_metrics['RMSE']} MAPE={val_metrics['MAPE_pct']}% "
              f"| best params={search.best_params_}")

    # 5. Model selection --------------------------------------------------
    print("\n[5/7] Selecting best model by validation MAE ...")
    best_name = min(val_results, key=lambda k: val_results[k]["MAE"])
    best_search = fitted_search[best_name]
    print(f"      Selected: {best_name} (val MAE={val_results[best_name]['MAE']})")

    # 6. Refit on train+val, evaluate once on test -------------------------
    print("\n[6/7] Refitting best model on train+validation, evaluating on held-out test set ...")
    # best_search.best_estimator_.named_steps["model"] already carries the
    # winning hyperparameters (RandomizedSearchCV clones+refits internally).
    tuned_model = best_search.best_estimator_.named_steps["model"]
    final_pipe = Pipeline([("preprocess", build_preprocessor()), ("model", tuned_model)])
    final_pipe.fit(X_trainval, y_trainval)
    test_pred = final_pipe.predict(X_test)
    test_metrics = metrics(y_test, test_pred)
    print(f"      FINAL test metrics ({best_name}): {test_metrics}")

    residuals = y_test.values - test_pred
    residual_std = float(np.std(residuals))
    print(f"      Residual std (used as forecast uncertainty proxy): {residual_std:.3f} USD/ton")

    # 7. Persist artifacts --------------------------------------------------
    print("\n[7/7] Saving model artifact and training summary ...")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_pipe, MODEL_DIR / "best_model.joblib")

    summary.update({
        "candidate_validation_metrics": val_results,
        "selected_model": best_name,
        "selected_model_best_params": best_search.best_params_,
        "final_test_metrics": test_metrics,
        "forecast_residual_std_usd_per_ton": round(residual_std, 4),
        "feature_columns": {"numeric": NUMERIC_FEATURES, "categorical": CATEGORICAL_FEATURES},
        "target_column": TARGET_COLUMN,
        "notes": [
            "vessel_type is NOT used as a forecasting feature by design.",
            "freight_history was aggregated to (origin_port, destination_port, date) before modeling.",
            "All lag/seasonal features are leakage-safe: computed only from information strictly prior to each row's date.",
            "Split is chronological (70/15/15), not random, to avoid time-series leakage.",
            "TimeSeriesSplit(5) was used for hyperparameter CV on the training partition only.",
        ],
        "trained_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "training_duration_sec": round(time.time() - t0, 1),
    })
    with open(MODEL_DIR / "training_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"\nDone in {summary['training_duration_sec']}s.")
    print(f"Model saved to:   {MODEL_DIR / 'best_model.joblib'}")
    print(f"Summary saved to: {MODEL_DIR / 'training_summary.json'}")


if __name__ == "__main__":
    main()
