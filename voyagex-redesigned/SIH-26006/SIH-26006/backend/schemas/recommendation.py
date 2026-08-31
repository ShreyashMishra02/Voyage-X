from datetime import date
from typing import List
from typing import Optional
from pydantic import BaseModel, Field, model_validator


# -------------------------
# REQUEST MODELS
# -------------------------


class ShippingWindow(BaseModel):
    start: date
    end: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end < self.start:
            raise ValueError("Shipping window end date must be after start date")

        return self


class RecommendationRequest(BaseModel):
    origin_port: str = Field(..., min_length=1)
    destination_port: str = Field(..., min_length=1)
    cargo_type: str = Field(..., min_length=1)
    cargo_quantity: float = Field(..., gt=0)
    shipping_window: ShippingWindow


# -------------------------
# RESPONSE MODELS
# -------------------------


class RequestSummary(BaseModel):
    origin_port: str
    destination_port: str
    cargo_type: str
    cargo_quantity_tonnes: float
    shipping_window: str
    as_of_date: str


class ComponentScores(BaseModel):
    cost: float
    transit_time: float
    operational_risk: float
    emissions: float


class RiskBreakdown(BaseModel):
    market_risk: str
    port_risk: str
    weather_risk: str
    operational_risk: str


class RiskExplanation(BaseModel):
    market_risk: str
    port_risk: str
    weather_risk: str
    operational_risk: str


class RecommendationOption(BaseModel):
    charter_window: str
    vessel_type: str

    predicted_freight_rate_usd_per_ton: float
    forecast_uncertainty_std_usd_per_ton: float

    expected_transit_days: float
    total_estimated_voyage_cost_usd: float
    estimated_co2_per_tonne_cargo: float

    overall_score: float
    component_scores: ComponentScores

    capacity_utilisation_pct: float

    overall_risk: str
    risk_breakdown: RiskBreakdown
    risk_explanation: RiskExplanation

    idle_deadheading_strategy: str
    estimated_idle_days: float
    ballast_distance_nm: float

    feasibility_warnings: List[str]
    reasons: List[str]


class InfeasibleVessel(BaseModel):
    vessel_type: str
    reasons: List[str]


class RecommendationResult(BaseModel):
    request_summary: RequestSummary
    recommended: Optional[RecommendationOption] = None
    alternatives: List[RecommendationOption]
    infeasible_summary: List[InfeasibleVessel]
    notes: List[str]


class RecommendationResponse(BaseModel):
    result: RecommendationResult
