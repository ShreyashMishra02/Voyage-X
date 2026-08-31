from backend.schemas.forecast import ForecastRequest
from backend.database.repository import get_data, DataRepository
from pipeline.enrichment import build_feature_records
from pipeline.orchestrator import get_reference_date
from pipeline.validation import validate_request
from models.forecasting.model_loader import get_forecasting_model


def get_forecast(data: ForecastRequest):
    """
    Generate freight-rate forecasts for every candidate charter month
    inside the requested shipping window and forecasting horizon.
    """

    # --------------------------------------------------------
    # 1. Load cached project data
    # --------------------------------------------------------
    repository = get_data()

    # --------------------------------------------------------
    # 2. Determine the latest available reference date
    # --------------------------------------------------------
    as_of_date = get_reference_date(repository)

    # --------------------------------------------------------
    # 3. Validate and normalize the five user inputs
    # --------------------------------------------------------
    request = validate_request(
        origin_port=data.origin_port,
        destination_port=data.destination_port,
        cargo_type=data.cargo_type,
        cargo_quantity=data.cargo_quantity,
        shipping_window={
            "start": data.shipping_window.start,
            "end": data.shipping_window.end,
        },
        as_of_date=as_of_date,
        data=repository,
    )

    # --------------------------------------------------------
    # 4. Build model-ready feature records
    #
    # One row = one candidate charter month.
    # --------------------------------------------------------
    feature_records = build_feature_records(
        request=request,
        as_of_date=as_of_date,
        data=repository,
    )

    if feature_records.empty:
        raise ValueError(
            "No forecastable charter month was generated for the "
            "requested shipping window."
        )

    # --------------------------------------------------------
    # 5. Load trained model
    # --------------------------------------------------------
    model = get_forecasting_model()

    # --------------------------------------------------------
    # 6. Generate predictions
    # --------------------------------------------------------
    forecast_df = model.predict(feature_records)

    # --------------------------------------------------------
    # 7. Convert predictions into API-safe dictionaries
    # --------------------------------------------------------
    forecasts = []

    for _, row in forecast_df.iterrows():
        uncertainty = row["forecast_uncertainty_std"]

        forecasts.append(
            {
                "forecast_date": row["forecast_date"].date(),
                "predicted_freight_rate_usd_per_ton": float(
                    row["predicted_freight_rate_usd_ton"]
                ),
                "forecast_uncertainty_std_usd_per_ton": (
                    float(uncertainty) if uncertainty is not None else None
                ),
            }
        )

    # --------------------------------------------------------
    # 8. Build final API response
    # --------------------------------------------------------
    return {
        "request_summary": {
            "origin_port": request.origin_port,
            "destination_port": request.destination_port,
            "cargo_type": request.cargo_type,
            "cargo_quantity_tonnes": request.cargo_quantity,
            "shipping_window": (
                f"{request.window_start.date()} to {request.window_end.date()}"
            ),
        },
        "model_name": model.model_name,
        "as_of_date": as_of_date.date(),
        "forecasts": forecasts,
    }
