from functools import lru_cache

from models.forecasting.inference import ForecastingModel


@lru_cache(maxsize=1)
def get_forecasting_model() -> ForecastingModel:
    """
    Load the trained forecasting model once and reuse it.

    The model artifact is loaded from disk only once per
    application process. Both the forecast API and the
    recommendation pipeline reuse the same model instance.
    """
    return ForecastingModel()