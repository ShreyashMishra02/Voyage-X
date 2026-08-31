"""
pipeline/validation.py
========================
Validates the five user-facing inputs before anything else runs.
Raises ValidationError with a clear, specific message on failure.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

import pandas as pd

from config import CARGO_QUANTITY_MIN_TONNES, CARGO_QUANTITY_MAX_TONNES
from backend.database.repository import get_data, DataRepository


class ValidationError(Exception):
    """Raised when one of the five user inputs fails validation."""


@dataclass
class UserRequest:
    origin_port: str
    destination_port: str
    cargo_type: str
    cargo_quantity: float
    window_start: pd.Timestamp
    window_end: pd.Timestamp


def parse_shipping_window(window):
    """
    Accepts:
      - dict: {"start": "2026-09-01", "end": "2026-11-30"}
      - string: "2026-09-01:2026-11-30" or "2026-09:2026-11"
    Returns (pd.Timestamp start, pd.Timestamp end).
    """
    if isinstance(window, dict):
        start_raw, end_raw = window.get("start"), window.get("end")
    elif isinstance(window, str):
        parts = [p.strip() for p in window.replace("to", ":").split(":")]
        if len(parts) != 2:
            raise ValidationError(
                f"shipping_window string must be 'START:END', got '{window}'"
            )
        start_raw, end_raw = parts
    elif isinstance(window, (tuple, list)) and len(window) == 2:
        start_raw, end_raw = window
    else:
        raise ValidationError(f"Unsupported shipping_window format: {window!r}")

    try:
        start = pd.Timestamp(start_raw)
        end = pd.Timestamp(end_raw)
        # if only "YYYY-MM" was given, extend end to the last day of that month
        if isinstance(end_raw, str) and len(end_raw.strip()) == 7:
            end = end + pd.offsets.MonthEnd(0)
    except Exception as exc:  # noqa: BLE001
        raise ValidationError(f"Could not parse shipping_window dates: {exc}") from exc

    if end < start:
        raise ValidationError("shipping_window end date is before start date")
    return start, end


def validate_request(
    origin_port: str,
    destination_port: str,
    cargo_type: str,
    cargo_quantity: float,
    shipping_window,
    as_of_date: Optional[pd.Timestamp] = None,
    data: Optional[DataRepository] = None,
) -> UserRequest:
    data = data or get_data()
    ports = data.ports
    origins = set(ports[ports.role == "origin"].port_name)
    destinations = set(ports[ports.role == "destination"].port_name)

    if not isinstance(origin_port, str) or origin_port not in origins:
        raise ValidationError(
            f"origin_port '{origin_port}' is not a supported origin port. "
            f"Supported origins: {sorted(origins)}"
        )
    if not isinstance(destination_port, str) or destination_port not in destinations:
        raise ValidationError(
            f"destination_port '{destination_port}' is not a supported East Coast India "
            f"destination port. Supported destinations: {sorted(destinations)}"
        )
    if origin_port == destination_port:
        raise ValidationError("origin_port and destination_port must differ")

    if not isinstance(cargo_type, str) or not cargo_type.strip():
        raise ValidationError("cargo_type must be a non-empty string")
    cargo_types = data.cargo_types
    known_cargo_types = {c.lower(): c for c in cargo_types.cargo_type}
    if cargo_type.strip().lower() not in known_cargo_types:
        raise ValidationError(
            f"cargo_type '{cargo_type}' is not a recognised bulk cargo type. "
            f"Supported cargo types: {sorted(cargo_types.cargo_type.tolist())}"
        )
    # Normalise to the canonical casing used in cargo_types.csv so downstream
    # lookups (stowage factor, historical matching) are exact-match safe.
    cargo_type = known_cargo_types[cargo_type.strip().lower()]

    try:
        cargo_quantity = float(cargo_quantity)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            f"cargo_quantity must be numeric, got {cargo_quantity!r}"
        ) from exc
    if cargo_quantity <= 0:
        raise ValidationError("cargo_quantity must be positive")
    if not (CARGO_QUANTITY_MIN_TONNES <= cargo_quantity <= CARGO_QUANTITY_MAX_TONNES):
        raise ValidationError(
            f"cargo_quantity {cargo_quantity:,.0f}t is outside the plausible bulk-cargo "
            f"range [{CARGO_QUANTITY_MIN_TONNES:,}, {CARGO_QUANTITY_MAX_TONNES:,}] tonnes"
        )

    window_start, window_end = parse_shipping_window(shipping_window)

    if as_of_date is not None and window_end < as_of_date:
        raise ValidationError(
            f"shipping_window ({window_start.date()} - {window_end.date()}) is entirely "
            f"in the past relative to the reference date {as_of_date.date()}"
        )

    return UserRequest(
        origin_port=origin_port,
        destination_port=destination_port,
        cargo_type=cargo_type,
        cargo_quantity=cargo_quantity,
        window_start=window_start,
        window_end=window_end,
    )
