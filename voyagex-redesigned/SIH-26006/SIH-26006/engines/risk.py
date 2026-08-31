"""
engines/risk.py
=================
Deterministic risk-analysis engine (NOT an ML model).

Produces LOW / MEDIUM / HIGH classifications (with an explanation) for:
  - market_risk       (forecast uncertainty + historical route volatility)
  - port_risk          (origin + destination congestion_index)
  - weather_risk        (climatological weather_risk_index for the target month)
  - operational_risk    (idle days, turnaround, follow-on employment availability)
  - overall_risk         (average of the four components)

All four sub-scores and the overall score are normalised to a 0-1 scale so
they can be classified with the same thresholds (config.RISK_LOW_MAX /
RISK_MED_MAX) and consumed directly by the optimisation engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from config import RISK_LOW_MAX, RISK_MED_MAX
from backend.database.repository import get_data, DataRepository
from pipeline.features import route_level_freight

# Reference CV (coefficient of variation) treated as "maximally risky" for
# normalisation purposes — freight rate volatility at or above this level
# maps to a market-risk score of 1.0. Documented assumption, not fitted.
_HIGH_VOLATILITY_CV_REFERENCE = 0.20
_HIGH_IDLE_DAYS_REFERENCE = 6.0
_HIGH_TURNAROUND_DAYS_REFERENCE = 6.0
# Weighting of climatological weather severity vs. disruption probability
# within the weather_risk component (documented assumption).
_WEATHER_INDEX_WEIGHT = 0.6
_DISRUPTION_PROBABILITY_WEIGHT = 0.4


def classify(score: float) -> str:
    if score < RISK_LOW_MAX:
        return "LOW"
    if score < RISK_MED_MAX:
        return "MEDIUM"
    return "HIGH"


@dataclass
class RiskAssessment:
    market_risk: str
    port_risk: str
    weather_risk: str
    operational_risk: str
    overall_risk: str
    market_risk_score: float
    port_risk_score: float
    weather_risk_score: float
    operational_risk_score: float
    overall_risk_score: float
    explanation: dict


def assess_risk(
    origin_port: str,
    destination_port: str,
    cargo_type: str,
    vessel_type: str,
    target_month: int,
    predicted_rate: float,
    forecast_uncertainty_std: Optional[float],
    idle_days: float,
    turnaround_days: float,
    next_employment_available: bool,
    data: DataRepository | None = None,
) -> RiskAssessment:
    data = data or get_data()
    ports = data.ports
    weather = data.weather
    freight = data.freight
    route_freight = route_level_freight(freight)

    # --- market risk -------------------------------------------------
    cv_forecast = (
        (forecast_uncertainty_std / predicted_rate)
        if (forecast_uncertainty_std and predicted_rate)
        else 0.0
    )
    route_hist = route_freight[
        (route_freight.origin_port == origin_port)
        & (route_freight.destination_port == destination_port)
        & (route_freight.cargo_type == cargo_type)
    ]
    if len(route_hist) > 1 and route_hist.freight_rate_usd_ton.mean() > 0:
        cv_historical = (
            route_hist.freight_rate_usd_ton.std()
            / route_hist.freight_rate_usd_ton.mean()
        )
    else:
        cv_historical = cv_forecast
    market_risk_score = float(
        np.clip(
            np.mean([cv_forecast, cv_historical]) / _HIGH_VOLATILITY_CV_REFERENCE, 0, 1
        )
    )

    # --- port risk (congestion) ---------------------------------------
    origin_congestion = ports.loc[
        ports.port_name == origin_port, "congestion_index"
    ].iloc[0]
    dest_congestion = ports.loc[
        ports.port_name == destination_port, "congestion_index"
    ].iloc[0]
    port_risk_score = float(np.clip((origin_congestion + dest_congestion) / 2, 0, 1))

    # --- weather risk (climatological, for the target month) ----------
    # Combines weather_risk_index (climatological severity) AND
    # disruption_probability (likelihood of an actual delay/disruption
    # event) — the previous implementation only used weather_risk_index
    # and ignored disruption_probability despite it being available.
    dest_weather = weather[
        (weather.location == destination_port) & (weather.date.dt.month == target_month)
    ]
    origin_weather = weather[
        (weather.location == origin_port) & (weather.date.dt.month == target_month)
    ]
    combined_weather = pd.concat([dest_weather, origin_weather])
    if len(combined_weather):
        weather_index_avg = float(combined_weather.weather_risk_index.mean())
        disruption_prob_avg = float(combined_weather.disruption_probability.mean())
    else:
        weather_index_avg, disruption_prob_avg = 0.15, 0.10
    weather_risk_score = float(
        np.clip(
            _WEATHER_INDEX_WEIGHT * weather_index_avg
            + _DISRUPTION_PROBABILITY_WEIGHT * disruption_prob_avg,
            0,
            1,
        )
    )

    # --- operational risk (idle time, turnaround, employment) --------
    idle_component = np.clip(idle_days / _HIGH_IDLE_DAYS_REFERENCE, 0, 1)
    turnaround_component = np.clip(
        turnaround_days / _HIGH_TURNAROUND_DAYS_REFERENCE, 0, 1
    )
    employment_component = 0.0 if next_employment_available else 0.4
    operational_risk_score = float(
        np.clip(
            np.mean([idle_component, turnaround_component]) + employment_component, 0, 1
        )
    )

    overall_risk_score = float(
        np.mean(
            [
                market_risk_score,
                port_risk_score,
                weather_risk_score,
                operational_risk_score,
            ]
        )
    )

    explanation = {
        "market_risk": (
            f"Forecast uncertainty ~{cv_forecast:.0%} of predicted rate; historical "
            f"{cargo_type} rate volatility on this route ~{cv_historical:.0%}."
        ),
        "port_risk": (
            f"Average congestion index {port_risk_score:.2f} across {origin_port} "
            f"({origin_congestion:.2f}) and {destination_port} ({dest_congestion:.2f})."
        ),
        "weather_risk": (
            f"Climatological weather-risk index {weather_index_avg:.2f} and disruption "
            f"probability {disruption_prob_avg:.2f} for month {target_month} at "
            f"{origin_port}/{destination_port} (combined score {weather_risk_score:.2f})."
        ),
        "operational_risk": (
            f"Expected idle days {idle_days:.1f}, turnaround {turnaround_days:.1f} days, "
            f"follow-on employment {'confirmed' if next_employment_available else 'NOT confirmed'}."
        ),
    }

    return RiskAssessment(
        market_risk=classify(market_risk_score),
        port_risk=classify(port_risk_score),
        weather_risk=classify(weather_risk_score),
        operational_risk=classify(operational_risk_score),
        overall_risk=classify(overall_risk_score),
        market_risk_score=round(market_risk_score, 3),
        port_risk_score=round(port_risk_score, 3),
        weather_risk_score=round(weather_risk_score, 3),
        operational_risk_score=round(operational_risk_score, 3),
        overall_risk_score=round(overall_risk_score, 3),
        explanation=explanation,
    )
