"""
engines/optimisation.py
=========================
Weighted multi-factor optimisation over every FEASIBLE (vessel_type,
candidate charter month) combination.

Factors and MVP weights (config.OPTIMISATION_WEIGHTS):
  cost              40%  — forecast freight cost + vessel charter/operating cost
  transit_time      25%  — route transit days
  operational_risk  20%  — overall risk score from engines/risk.py
                            (market + port + weather + operational risk combined)
  emissions         15%  — estimated CO2 per tonne of cargo carried (see
                            config.FUEL_CONSUMPTION_TPD for the documented
                            estimation assumption)

Every factor is normalised to a 0-100 score via min-max scaling ACROSS the
candidate set for this specific query (lower raw cost/time/risk/emissions
=> higher score), then combined with the configured weights. The cheapest
option is therefore not automatically the winner — see README for a worked
example.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import numpy as np
import pandas as pd

from config import (
    OPTIMISATION_WEIGHTS,
    TOP_N_RECOMMENDATIONS,
    FUEL_CONSUMPTION_TPD,
    CO2_EMISSION_FACTOR_T_PER_T_FUEL,
)
from backend.database.repository import get_data, DataRepository
from engines.feasibility import evaluate_feasibility  # noqa: E402
from engines.risk import assess_risk  # noqa: E402
from engines.idle_deadheading import assess_idle_deadheading  # noqa: E402


@dataclass
class CandidateOption:
    vessel_type: str
    forecast_date: pd.Timestamp
    predicted_freight_rate_usd_ton: float
    forecast_uncertainty_std: float
    transit_days: float
    total_estimated_cost_usd: float
    estimated_co2_per_tonne: float
    risk: object  # RiskAssessment
    idle: object  # IdleDeadheadingAssessment
    feasibility_warnings: List[str] = field(default_factory=list)
    capacity_utilisation_pct: float = 0.0
    component_scores: dict = field(default_factory=dict)
    overall_score: float = 0.0


def _minmax_score(values: List[float], invert: bool = True) -> List[float]:
    """Min-max normalise to 0-100. invert=True means lower raw value -> higher score."""
    lo, hi = min(values), max(values)
    if hi == lo:
        return [100.0] * len(values)
    scaled = [(v - lo) / (hi - lo) for v in values]
    if invert:
        scaled = [1 - s for s in scaled]
    return [round(s * 100, 2) for s in scaled]


def generate_ranked_options(
    request,
    forecast_df: pd.DataFrame,
    weights: dict = None,
    data: DataRepository | None = None,
) -> List[CandidateOption]:
    """
    request: pipeline.validation.UserRequest
    forecast_df: output of models.forecasting.inference.ForecastingModel.predict()
                 (one row per candidate forecast_date)
    """
    weights = weights or OPTIMISATION_WEIGHTS
    data = data or get_data()
    vessels = data.vessels.set_index("vessel_type")
    ops = data.operations

    feasibility_results = evaluate_feasibility(
        request.origin_port,
        request.destination_port,
        request.cargo_quantity,
        request.cargo_type,
    )
    feasible_vessels = {r.vessel_type: r for r in feasibility_results if r.feasible}

    if not feasible_vessels:
        return []

    raw_candidates = []
    for _, fc_row in forecast_df.iterrows():
        for vessel_type, feas in feasible_vessels.items():
            v = vessels.loc[vessel_type]
            transit_days = float(fc_row.transit_days)

            freight_cost = (
                fc_row.predicted_freight_rate_usd_ton * request.cargo_quantity
            )
            charter_cost = v.daily_cost_usd * transit_days
            total_cost = freight_cost + charter_cost

            fuel_tonnes = FUEL_CONSUMPTION_TPD[vessel_type] * transit_days
            co2_tonnes = fuel_tonnes * CO2_EMISSION_FACTOR_T_PER_T_FUEL
            co2_per_tonne_cargo = co2_tonnes / request.cargo_quantity

            idle = assess_idle_deadheading(
                vessel_type, request.destination_port, ops=ops, data=data
            )
            risk = assess_risk(
                origin_port=request.origin_port,
                destination_port=request.destination_port,
                cargo_type=request.cargo_type,
                vessel_type=vessel_type,
                target_month=fc_row.forecast_date.month,
                predicted_rate=fc_row.predicted_freight_rate_usd_ton,
                forecast_uncertainty_std=fc_row.forecast_uncertainty_std,
                idle_days=idle.estimated_idle_days,
                turnaround_days=idle.expected_turnaround_days,
                next_employment_available=idle.next_employment_available,
                data=data,
            )

            raw_candidates.append(
                CandidateOption(
                    vessel_type=vessel_type,
                    forecast_date=fc_row.forecast_date,
                    predicted_freight_rate_usd_ton=round(
                        float(fc_row.predicted_freight_rate_usd_ton), 2
                    ),
                    forecast_uncertainty_std=fc_row.forecast_uncertainty_std,
                    transit_days=round(transit_days, 2),
                    total_estimated_cost_usd=round(total_cost, 2),
                    estimated_co2_per_tonne=round(co2_per_tonne_cargo, 4),
                    risk=risk,
                    idle=idle,
                    feasibility_warnings=feas.warnings,
                    capacity_utilisation_pct=feas.capacity_utilisation_pct,
                )
            )

    if not raw_candidates:
        return []

    costs = [c.total_estimated_cost_usd for c in raw_candidates]
    transits = [c.transit_days for c in raw_candidates]
    risks = [c.risk.overall_risk_score for c in raw_candidates]
    emissions = [c.estimated_co2_per_tonne for c in raw_candidates]

    cost_scores = _minmax_score(costs)
    transit_scores = _minmax_score(transits)
    risk_scores = _minmax_score(risks)
    emission_scores = _minmax_score(emissions)

    for c, cs, ts, rs, es in zip(
        raw_candidates, cost_scores, transit_scores, risk_scores, emission_scores
    ):
        c.component_scores = {
            "cost": cs,
            "transit_time": ts,
            "operational_risk": rs,
            "emissions": es,
        }
        c.overall_score = round(
            weights["cost"] * cs
            + weights["transit_time"] * ts
            + weights["operational_risk"] * rs
            + weights["emissions"] * es,
            2,
        )

    ranked = sorted(raw_candidates, key=lambda c: c.overall_score, reverse=True)
    return ranked[: max(TOP_N_RECOMMENDATIONS, 1)] if TOP_N_RECOMMENDATIONS else ranked
