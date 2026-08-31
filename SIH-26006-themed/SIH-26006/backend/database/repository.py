"""Centralised, cached access to the project's runtime data.

Business logic should ask this repository for tables instead of reading
CSV files directly. Runtime data is loaded from Supabase/PostgreSQL,
allowing the ML + decision engines to remain independent of the
underlying storage layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import pandas as pd

from .supabase_client import supabase


@dataclass(frozen=True)
class DataRepository:
    """All source tables required by the ML + decision layer."""

    freight: pd.DataFrame
    market: pd.DataFrame
    routes: pd.DataFrame
    cargo_types: pd.DataFrame
    ports: pd.DataFrame
    vessels: pd.DataFrame
    operations: pd.DataFrame
    weather: pd.DataFrame

    @classmethod
    def from_supabase(cls) -> "DataRepository":
        """Load all runtime tables from Supabase."""

        def load_table(
            table_name: str,
            date_columns: list[str] | None = None,
        ) -> pd.DataFrame:
            response = supabase.table(table_name).select("*").execute()

            if response.data is None:
                raise RuntimeError(
                    f"Failed to load table '{table_name}' from Supabase."
                )

            df = pd.DataFrame(response.data)

            if date_columns:
                for column in date_columns:
                    if column in df.columns:
                        df[column] = pd.to_datetime(df[column])

            return df

        return cls(
            freight=load_table(
                "freight_history",
                date_columns=["date"],
            ),
            market=load_table(
                "market_data",
                date_columns=["date"],
            ),
            routes=load_table("routes"),
            cargo_types=load_table("cargo_types"),
            ports=load_table("ports"),
            vessels=load_table("vessels"),
            operations=load_table("operations"),
            weather=load_table(
                "weather_risk",
                date_columns=["date"],
            ),
        )


@lru_cache(maxsize=1)
def get_data() -> DataRepository:
    """Load all runtime tables once per process from Supabase."""

    return DataRepository.from_supabase()
