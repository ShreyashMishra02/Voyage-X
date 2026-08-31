"""
engines/feasibility.py
========================
Deterministic, rule-based feasibility engine (NOT an ML model).

For a given cargo_quantity + origin_port + destination_port + cargo_type,
evaluates EVERY vessel class in vessels.csv and returns which are
feasible, which are rejected (with reasons), and soft warnings for
feasible ones. The user never enters a vessel type.

Hard constraints (violation => rejected):
  - cargo_quantity > vessel capacity_dwt (deadweight limit)
  - cargo_quantity > vessel grain_capacity_m3 / cargo stowage_factor
    (CUBIC/volumetric limit — Phase 4 correction: a bulky, low-density
    cargo like Grain can exceed a vessel's hold VOLUME before it exceeds
    its DWT, a real bulk-shipping constraint. This is how cargo_type now
    meaningfully participates in feasibility, not just validation.)
  - vessel draft_m > origin OR destination port max_draft_m
  - vessel loa_m   > origin OR destination port max_loa_m
  - vessel beam_m  > origin OR destination port max_beam_m

Soft factors (feasible, but flagged):
  - cargo_quantity far below vessel capacity (under-utilisation)
  - vessel class has no recorded next-employment availability at the
    destination port in operations.csv (availability risk — handled
    further downstream by the idle/deadheading engine + optimisation)
  - this origin port has no historical export data for the requested
    cargo_type (data-availability note, not a physical infeasibility)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import pandas as pd

from config import MIN_UTILISATION_WARNING
from backend.database.repository import get_data, DataRepository


@dataclass
class FeasibilityResult:
    vessel_type: str
    feasible: bool
    rejection_reasons: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    capacity_utilisation_pct: float = 0.0
    draft_margin_m: float = 0.0
    loa_margin_m: float = 0.0
    beam_margin_m: float = 0.0
    cubic_capacity_margin_tonnes: float = 0.0


def evaluate_feasibility(
    origin_port: str,
    destination_port: str,
    cargo_quantity: float,
    cargo_type: str,
    ports: pd.DataFrame = None,
    vessels: pd.DataFrame = None,
    ops: pd.DataFrame = None,
    cargo_types: pd.DataFrame = None,
    freight_history: pd.DataFrame = None,
    data: DataRepository = None,
) -> List[FeasibilityResult]:
    data = data or get_data()
    ports = ports if ports is not None else data.ports
    vessels = vessels if vessels is not None else data.vessels
    ops = ops if ops is not None else data.operations
    cargo_types = cargo_types if cargo_types is not None else data.cargo_types
    freight_history = freight_history if freight_history is not None else data.freight

    origin_row = ports[ports.port_name == origin_port].iloc[0]
    dest_row = ports[ports.port_name == destination_port].iloc[0]

    cargo_match = cargo_types[cargo_types.cargo_type == cargo_type]
    if len(cargo_match):
        stowage_factor = float(cargo_match.iloc[0].stowage_factor_m3_per_ton)
    else:
        stowage_factor = float(cargo_types.stowage_factor_m3_per_ton.mean())

    origin_has_cargo_history = (
        len(
            freight_history[
                (freight_history.origin_port == origin_port)
                & (freight_history.cargo_type == cargo_type)
            ]
        )
        > 0
    )

    results = []
    for _, v in vessels.iterrows():
        reasons = []
        warnings = []

        if cargo_quantity > v.capacity_dwt:
            reasons.append(
                f"Cargo quantity ({cargo_quantity:,.0f}t) exceeds {v.vessel_type} deadweight "
                f"capacity ({v.capacity_dwt:,.0f}t DWT)"
            )

        cubic_capacity_tonnes = v.grain_capacity_m3 / stowage_factor
        cubic_margin = cubic_capacity_tonnes - cargo_quantity
        if cubic_margin < 0:
            reasons.append(
                f"{cargo_type} cargo ({cargo_quantity:,.0f}t at {stowage_factor} m3/t = "
                f"{cargo_quantity * stowage_factor:,.0f} m3) exceeds {v.vessel_type}'s cubic/grain "
                f"capacity ({v.grain_capacity_m3:,.0f} m3, i.e. {cubic_capacity_tonnes:,.0f}t of "
                f"this cargo type) even though it may be within its DWT limit"
            )

        draft_margin = min(origin_row.max_draft_m, dest_row.max_draft_m) - v.draft_m
        if draft_margin < 0:
            limiting_port = (
                origin_port
                if origin_row.max_draft_m < dest_row.max_draft_m
                else destination_port
            )
            reasons.append(
                f"{v.vessel_type} draft ({v.draft_m}m) exceeds {limiting_port} max draft "
                f"({min(origin_row.max_draft_m, dest_row.max_draft_m)}m)"
            )

        loa_margin = min(origin_row.max_loa_m, dest_row.max_loa_m) - v.loa_m
        if loa_margin < 0:
            limiting_port = (
                origin_port
                if origin_row.max_loa_m < dest_row.max_loa_m
                else destination_port
            )
            reasons.append(
                f"{v.vessel_type} LOA ({v.loa_m}m) exceeds {limiting_port} max LOA "
                f"({min(origin_row.max_loa_m, dest_row.max_loa_m)}m)"
            )

        beam_margin = min(origin_row.max_beam_m, dest_row.max_beam_m) - v.beam_m
        if beam_margin < 0:
            limiting_port = (
                origin_port
                if origin_row.max_beam_m < dest_row.max_beam_m
                else destination_port
            )
            reasons.append(
                f"{v.vessel_type} beam ({v.beam_m}m) exceeds {limiting_port} max beam "
                f"({min(origin_row.max_beam_m, dest_row.max_beam_m)}m)"
            )

        utilisation = cargo_quantity / v.capacity_dwt
        if not reasons and utilisation < MIN_UTILISATION_WARNING:
            warnings.append(
                f"Cargo uses only {utilisation:.0%} of {v.vessel_type} capacity — "
                f"a smaller vessel class may be more economical"
            )

        dest_ops = ops[
            (ops.vessel_type == v.vessel_type) & (ops.port == destination_port)
        ]
        if (
            not reasons
            and len(dest_ops)
            and not bool(dest_ops.iloc[0].next_employment_available)
        ):
            warnings.append(
                f"{v.vessel_type} has no confirmed follow-on employment recorded at "
                f"{destination_port} — elevated idle-time risk (see idle/deadheading analysis)"
            )

        if not reasons and not origin_has_cargo_history:
            warnings.append(
                f"No historical {cargo_type} export data found for {origin_port} — "
                f"forecast/enrichment falls back to related history (see enrichment source notes)"
            )

        results.append(
            FeasibilityResult(
                vessel_type=v.vessel_type,
                feasible=(len(reasons) == 0),
                rejection_reasons=reasons,
                warnings=warnings,
                capacity_utilisation_pct=round(utilisation * 100, 1),
                draft_margin_m=round(draft_margin, 2),
                loa_margin_m=round(loa_margin, 2),
                beam_margin_m=round(beam_margin, 2),
                cubic_capacity_margin_tonnes=round(cubic_margin, 1),
            )
        )

    return results
