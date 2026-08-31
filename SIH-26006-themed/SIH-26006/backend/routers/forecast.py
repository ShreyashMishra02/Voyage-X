from fastapi import APIRouter, HTTPException

from backend.schemas.forecast import (
    ForecastRequest,
    ForecastResponse,
)
from backend.services.forecast_service import get_forecast
from pipeline.validation import ValidationError


router = APIRouter(
    prefix="/api/forecast",
    tags=["Forecasting"],
)


@router.post(
    "/",
    response_model=ForecastResponse,
    summary="Forecast freight rates",
)
def create_forecast(data: ForecastRequest):

    try:
        result = get_forecast(data)

        return {"result": result}

    except ValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Forecasting model artifact not found: {exc}",
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc
