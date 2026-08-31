"""Single public entry point for the complete recommendation workflow."""

from __future__ import annotations
import pandas as pd
from backend.database.repository import get_data, DataRepository
from engines.feasibility import evaluate_feasibility
from engines.optimisation import generate_ranked_options
from engines.recommendation import build_recommendation
from pipeline.enrichment import build_feature_records
from pipeline.validation import validate_request
from models.forecasting.model_loader import get_forecasting_model


def get_reference_date(data=None) -> pd.Timestamp:
    """Return the latest market date available to the system."""
    data = data or get_data()
    return data.market["date"].max()


def run_pipeline(
    origin_port,
    destination_port,
    cargo_type,
    cargo_quantity,
    shipping_window,
    verbose: bool = True,
):
    """Run validation -> ML forecast -> feasibility -> ranking -> recommendation."""
    data = get_data()
    as_of_date = get_reference_date(data)

    request = validate_request(
        origin_port,
        destination_port,
        cargo_type,
        cargo_quantity,
        shipping_window,
        as_of_date=as_of_date,
        data=data,
    )
    if verbose:
        print(f"[1/7] Input validated. Reference date (as-of): {as_of_date.date()}")

    feature_records = build_feature_records(request, as_of_date, data=data)
    if verbose:
        print(
            f"[2/7] Enriched {len(feature_records)} candidate charter month(s): "
            f"{[d.strftime('%b %Y') for d in feature_records.forecast_date]}"
        )

    model = get_forecasting_model()
    forecast_df = model.predict(feature_records)
    if verbose:
        print(f"[3/7] Forecast complete using model: {model.model_name}")
        for _, row in forecast_df.iterrows():
            print(
                f"       {row.forecast_date.strftime('%b %Y')}: "
                f"${row.predicted_freight_rate_usd_ton}/t (±{row.forecast_uncertainty_std})"
            )

    feasibility_results = evaluate_feasibility(
        request.origin_port,
        request.destination_port,
        request.cargo_quantity,
        request.cargo_type,
        data=data,
    )
    if verbose:
        print("[4/7] Feasibility:")
        for result in feasibility_results:
            status = "FEASIBLE" if result.feasible else "REJECTED"
            print(
                f"       {result.vessel_type:10s} {status:9s} "
                f"{result.rejection_reasons or result.warnings or ''}"
            )

    ranked_options = generate_ranked_options(request, forecast_df, data=data)
    if verbose:
        print(
            f"[5-6/7] Optimisation complete. "
            f"{len(ranked_options)} ranked option(s) returned."
        )

    recommendation = build_recommendation(
        request, ranked_options, feasibility_results, as_of_date
    )
    if verbose:
        print("[7/7] Recommendation generated.\n")

    return recommendation
