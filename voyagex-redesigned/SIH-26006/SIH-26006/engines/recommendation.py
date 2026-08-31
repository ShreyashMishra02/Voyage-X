"""
engines/recommendation.py
============================
Combines the 5 user inputs + enrichment + forecast + feasibility +
optimisation + risk + idle/deadheading into the final structured
recommendation. Decision first, reasons second, detail last.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from engines.optimisation import CandidateOption


@dataclass
class Recommendation:
    request_summary: dict
    recommended: dict
    alternatives: List[dict] = field(default_factory=list)
    infeasible_summary: List[dict] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


def _option_to_dict(opt: CandidateOption, reasons: List[str] = None) -> dict:
    return {
        "charter_window": opt.forecast_date.strftime("%B %Y"),
        "vessel_type": opt.vessel_type,
        "predicted_freight_rate_usd_per_ton": opt.predicted_freight_rate_usd_ton,
        "forecast_uncertainty_std_usd_per_ton": opt.forecast_uncertainty_std,
        "expected_transit_days": opt.transit_days,
        "total_estimated_voyage_cost_usd": opt.total_estimated_cost_usd,
        "estimated_co2_per_tonne_cargo": opt.estimated_co2_per_tonne,
        "overall_score": opt.overall_score,
        "component_scores": opt.component_scores,
        "capacity_utilisation_pct": opt.capacity_utilisation_pct,
        "overall_risk": opt.risk.overall_risk,
        "risk_breakdown": {
            "market_risk": opt.risk.market_risk,
            "port_risk": opt.risk.port_risk,
            "weather_risk": opt.risk.weather_risk,
            "operational_risk": opt.risk.operational_risk,
        },
        "risk_explanation": opt.risk.explanation,
        "idle_deadheading_strategy": opt.idle.strategy,
        "estimated_idle_days": opt.idle.estimated_idle_days,
        "ballast_distance_nm": opt.idle.ballast_distance_nm,
        "feasibility_warnings": opt.feasibility_warnings,
        "reasons": reasons or [],
    }


def _build_reasons(
    top: CandidateOption, runner_up: CandidateOption = None
) -> List[str]:
    reasons = []
    cs = top.component_scores
    if cs.get("cost", 0) >= 60:
        reasons.append(
            "Favourable freight + charter cost relative to other feasible options"
        )
    if cs.get("transit_time", 0) >= 60:
        reasons.append(f"Competitive transit time (~{top.transit_days:.1f} days)")
    if top.risk.overall_risk == "LOW":
        reasons.append(
            "Low overall risk (market, port congestion, weather, operations)"
        )
    elif top.risk.overall_risk == "MEDIUM":
        reasons.append(
            "Moderate overall risk — acceptable given the alternatives evaluated"
        )
    if cs.get("emissions", 0) >= 60:
        reasons.append(
            "Relatively lower estimated emissions per tonne of cargo carried"
        )
    if not top.feasibility_warnings:
        reasons.append(
            f"Well matched to cargo quantity ({top.capacity_utilisation_pct:.0f}% capacity utilisation)"
        )

    return reasons or [
        "Best overall balance of cost, transit time, risk and emissions among feasible options"
    ]


def build_recommendation(
    request, ranked_options: List[CandidateOption], feasibility_results, as_of_date
) -> Recommendation:
    request_summary = {
        "origin_port": request.origin_port,
        "destination_port": request.destination_port,
        "cargo_type": request.cargo_type,
        "cargo_quantity_tonnes": request.cargo_quantity,
        "shipping_window": f"{request.window_start.date()} to {request.window_end.date()}",
        "as_of_date": str(as_of_date.date()),
    }

    infeasible = [
        {"vessel_type": r.vessel_type, "reasons": r.rejection_reasons}
        for r in feasibility_results
        if not r.feasible
    ]

    notes = []
    if not ranked_options:
        notes.append(
            "No feasible vessel/date combination was found for this request. "
            "See infeasible_summary for rejection reasons."
        )
        return Recommendation(
            request_summary=request_summary,
            recommended=None,
            alternatives=[],
            infeasible_summary=infeasible,
            notes=notes,
        )

    top = ranked_options[0]
    reasons = _build_reasons(
        top, ranked_options[1] if len(ranked_options) > 1 else None
    )
    recommended = _option_to_dict(top, reasons)

    alternatives = []
    for alt in ranked_options[1:]:
        trade_offs = []
        if alt.total_estimated_cost_usd < top.total_estimated_cost_usd:
            trade_offs.append(
                f"Lower total estimated cost (${alt.total_estimated_cost_usd:,.0f} vs "
                f"${top.total_estimated_cost_usd:,.0f}), but overall score is lower "
                f"({alt.overall_score} vs {top.overall_score})."
            )
        if alt.risk.overall_risk != top.risk.overall_risk:
            trade_offs.append(
                f"Overall risk is {alt.risk.overall_risk} vs {top.risk.overall_risk} for the "
                f"recommended option."
            )
        if alt.transit_days != top.transit_days:
            trade_offs.append(
                f"Transit time {alt.transit_days:.1f} days vs {top.transit_days:.1f} days."
            )
        if not trade_offs:
            trade_offs.append(
                "Similar overall profile to the recommended option but a lower composite score."
            )
        alt_dict = _option_to_dict(alt, reasons=trade_offs)
        alternatives.append(alt_dict)

    if infeasible:
        notes.append(
            f"{len(infeasible)} vessel class(es) were excluded as infeasible: "
            + "; ".join(i["vessel_type"] for i in infeasible)
        )

    return Recommendation(
        request_summary=request_summary,
        recommended=recommended,
        alternatives=alternatives,
        infeasible_summary=infeasible,
        notes=notes,
    )
