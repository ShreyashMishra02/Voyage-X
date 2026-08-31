"""
run_recommendation.py
========================
LOCAL ENTRY POINT for the complete PS-26006 intelligence pipeline.

This simulates what a future frontend would send: the 5 user inputs.
It runs validation -> enrichment -> freight forecasting -> feasibility ->
optimisation -> risk analysis -> idle/deadheading analysis ->
recommendation, and prints a structured, logistics-manager-friendly
recommendation. No frontend, backend API, or database is involved.

USAGE (edit the REQUEST dict below, or pass a JSON file):
    python3 run_recommendation.py
    python3 run_recommendation.py path/to/request.json

Example request.json:
{
  "origin_port": "Newcastle",
  "destination_port": "Paradip",
  "cargo_type": "Coal",
  "cargo_quantity": 70000,
  "shipping_window": {"start": "2026-09-01", "end": "2026-11-30"}
}
"""

from __future__ import annotations

import json
import sys

from pipeline.orchestrator import run_pipeline
from pipeline.validation import ValidationError


DEFAULT_REQUEST = {
    "origin_port": "Newcastle",
    "destination_port": "Paradip",
    "cargo_type": "Coal",
    "cargo_quantity": 70000,
    "shipping_window": {"start": "2026-09-01", "end": "2026-11-30"},
}


from pipeline.orchestrator import run_pipeline


def print_recommendation(rec):
    print("=" * 72)
    print("REQUEST")
    print("=" * 72)
    for k, v in rec.request_summary.items():
        print(f"  {k}: {v}")

    if not rec.recommended:
        print("\nNO FEASIBLE RECOMMENDATION")
        for note in rec.notes:
            print(f"  - {note}")
        if rec.infeasible_summary:
            print("\nInfeasible vessel classes:")
            for i in rec.infeasible_summary:
                print(f"  - {i['vessel_type']}: {'; '.join(i['reasons'])}")
        return

    r = rec.recommended
    print("\n" + "=" * 72)
    print("🟢 RECOMMENDED OPTION")
    print("=" * 72)
    print(f"  Charter Window     : {r['charter_window']}")
    print(f"  Recommended Vessel : {r['vessel_type']}")
    print(f"  Expected Freight   : ~${r['predicted_freight_rate_usd_per_ton']}/tonne "
          f"(±{r['forecast_uncertainty_std_usd_per_ton']})")
    print(f"  Expected Transit   : {r['expected_transit_days']} days")
    print(f"  Est. Voyage Cost   : ${r['total_estimated_voyage_cost_usd']:,.0f}")
    print(f"  Est. CO2/tonne     : {r['estimated_co2_per_tonne_cargo']} t")
    print(f"  Overall Score      : {r['overall_score']}/100")
    print(f"  Overall Risk       : {r['overall_risk']}")

    print("\n  WHY THIS IS RECOMMENDED")
    for reason in r["reasons"]:
        print(f"   ✓ {reason}")

    print("\n  RISK BREAKDOWN")
    for k, v in r["risk_breakdown"].items():
        print(f"   - {k}: {v}")

    print(f"\n  IDLE / DEADHEADING STRATEGY\n   {r['idle_deadheading_strategy']}")

    if r["feasibility_warnings"]:
        print("\n  WARNINGS")
        for w in r["feasibility_warnings"]:
            print(f"   ! {w}")

    if rec.alternatives:
        print("\n" + "=" * 72)
        print("ALTERNATIVE OPTIONS")
        print("=" * 72)
        for i, alt in enumerate(rec.alternatives, start=1):
            print(f"\n  Alternative {i}: {alt['vessel_type']} — {alt['charter_window']} "
                  f"(score {alt['overall_score']}/100, risk {alt['overall_risk']})")
            print(f"    Freight ~${alt['predicted_freight_rate_usd_per_ton']}/t, "
                  f"transit {alt['expected_transit_days']} days")
            for reason in alt["reasons"]:
                print(f"    - {reason}")

    if rec.notes:
        print("\nNOTES")
        for n in rec.notes:
            print(f"  - {n}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            req = json.load(f)
    else:
        req = DEFAULT_REQUEST

    try:
        recommendation = run_pipeline(**req)
        print_recommendation(recommendation)
    except ValidationError as e:
        print(f"INPUT VALIDATION ERROR: {e}")
        sys.exit(1)
