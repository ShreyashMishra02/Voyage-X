"""
engines/idle_deadheading.py
==============================
Uses operations.csv to analyse expected idle time, ballast/deadheading
implications, and positioning strategy for a candidate vessel_type at the
destination port (where idle time and repositioning decisions happen after
discharge).
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from backend.database.repository import get_data, DataRepository


@dataclass
class IdleDeadheadingAssessment:
    vessel_type: str
    port: str
    expected_turnaround_days: float
    estimated_idle_days: float
    ballast_distance_nm: float
    next_employment_available: bool
    strategy: str


def assess_idle_deadheading(
    vessel_type: str,
    destination_port: str,
    ops: pd.DataFrame = None,
    data: DataRepository = None,
) -> IdleDeadheadingAssessment:
    if ops is None:
        ops = (data or get_data()).operations

    match = ops[(ops.vessel_type == vessel_type) & (ops.port == destination_port)]
    if len(match) == 0:
        # Deterministic fallback: vessel-type average across all ports
        # (never a random row).
        match = ops[ops.vessel_type == vessel_type]
        if len(match) == 0:
            match = ops  # last-resort: overall average

    row = match.mean(numeric_only=True)
    next_employment = (
        bool(match.next_employment_available.mode().iloc[0])
        if "next_employment_available" in match
        else True
    )

    idle_days = float(row.estimated_idle_days)
    turnaround = float(row.expected_turnaround_days)
    ballast = float(row.ballast_distance_nm)

    if idle_days >= 4 and not next_employment:
        strategy = (
            f"High idle-time risk ({idle_days:.1f} days) with no confirmed follow-on employment. "
            f"Recommend securing a follow-on voyage or nearby cargo opportunity before charter "
            f"confirmation to reduce ballast repositioning (~{ballast:.0f} nm)."
        )
    elif idle_days >= 4 and next_employment:
        strategy = (
            f"Moderate idle time expected ({idle_days:.1f} days) but a follow-on employment "
            f"opportunity is already recorded — idle exposure is manageable."
        )
    elif ballast >= 600:
        strategy = (
            f"Idle time is low ({idle_days:.1f} days), but ballast distance to next likely "
            f"employment is significant (~{ballast:.0f} nm) — consider positioning cargo "
            f"opportunities along the return route."
        )
    else:
        strategy = (
            f"Low idle-time risk ({idle_days:.1f} days) and manageable repositioning "
            f"(~{ballast:.0f} nm ballast). No specific mitigation required."
        )

    return IdleDeadheadingAssessment(
        vessel_type=vessel_type,
        port=destination_port,
        expected_turnaround_days=round(turnaround, 2),
        estimated_idle_days=round(idle_days, 2),
        ballast_distance_nm=round(ballast, 1),
        next_employment_available=next_employment,
        strategy=strategy,
    )
