from datetime import date
from typing import List

from pydantic import BaseModel, Field, model_validator


# ============================================================
# REQUEST MODELS
# ============================================================

class ForecastShippingWindow(BaseModel):
    start: date
    end: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end < self.start:
            raise ValueError(
                "Shipping window end date must be after start date"
            )
        return self


class ForecastRequest(BaseModel):
    origin_port: str = Field(..., min_length=1)
    destination_port: str = Field(..., min_length=1)
    cargo_type: str = Field(..., min_length=1)
    cargo_quantity: float = Field(..., gt=0)
    shipping_window: ForecastShippingWindow


# ============================================================
# RESPONSE MODELS
# ============================================================

class ForecastPrediction(BaseModel):
    forecast_date: date
    predicted_freight_rate_usd_per_ton: float
    forecast_uncertainty_std_usd_per_ton: float | None = None


class ForecastResult(BaseModel):
    request_summary: dict
    model_name: str
    as_of_date: date
    forecasts: List[ForecastPrediction]


class ForecastResponse(BaseModel):
    result: ForecastResult