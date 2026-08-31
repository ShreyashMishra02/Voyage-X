"""
tests/test_pipeline.py
========================
Test suite for the PS-26006 intelligence pipeline (Phase 4, corrected
architecture: vessel_type removed from forecasting, cargo_type
meaningfully wired through enrichment/feasibility/risk).

Uses only the Python standard library's `unittest` (no pytest dependency
required).

RUN:
    python3 -m unittest tests.test_pipeline -v
  or simply:
    python3 tests/test_pipeline.py
"""

from __future__ import annotations

import unittest
from dataclasses import replace

import numpy as np
import pandas as pd

from pipeline.validation import validate_request, parse_shipping_window, ValidationError  # noqa: E402
from pipeline.enrichment import (  # noqa: E402
    _route_distance_transit,
    _cargo_stowage_factor,
    _matching_history,
    _lag_averages,
    _seasonal_average,
    _project_market_features,
    build_feature_records,
)
from pipeline.features import (  # noqa: E402
    load_base_tables,
    route_level_freight,
    add_leakage_safe_lag_features,
    add_leakage_safe_seasonal_feature,
    TARGET_COLUMN,
    ROUTE_CARGO_KEY,
)
from engines.feasibility import evaluate_feasibility  # noqa: E402
from engines.risk import assess_risk, classify  # noqa: E402
from engines.idle_deadheading import assess_idle_deadheading  # noqa: E402
from engines.optimisation import generate_ranked_options  # noqa: E402
from engines.recommendation import build_recommendation  # noqa: E402
from config import DATA_DIR
from backend.database.repository import get_data, DataRepository
import run_recommendation


AS_OF = pd.Timestamp("2026-08-26")


class TestValidation(unittest.TestCase):
    def test_valid_input(self):
        req = validate_request(
            "Newcastle",
            "Paradip",
            "Coal",
            70000,
            {"start": "2026-09-01", "end": "2026-11-30"},
            as_of_date=AS_OF,
        )
        self.assertEqual(req.origin_port, "Newcastle")
        self.assertEqual(req.cargo_quantity, 70000.0)
        self.assertEqual(req.cargo_type, "Coal")

    def test_cargo_type_case_insensitive_normalised(self):
        req = validate_request(
            "Newcastle",
            "Paradip",
            "coal",
            70000,
            {"start": "2026-09-01", "end": "2026-11-30"},
            as_of_date=AS_OF,
        )
        self.assertEqual(req.cargo_type, "Coal")  # normalised to canonical casing

    def test_unrecognised_cargo_type_rejected(self):
        with self.assertRaises(ValidationError):
            validate_request(
                "Newcastle",
                "Paradip",
                "Unobtainium",
                70000,
                {"start": "2026-09-01", "end": "2026-11-30"},
                as_of_date=AS_OF,
            )

    def test_invalid_origin_port(self):
        with self.assertRaises(ValidationError):
            validate_request(
                "Rotterdam",
                "Paradip",
                "Coal",
                70000,
                {"start": "2026-09-01", "end": "2026-11-30"},
                as_of_date=AS_OF,
            )

    def test_invalid_destination_port(self):
        with self.assertRaises(ValidationError):
            validate_request(
                "Newcastle",
                "Mumbai",
                "Coal",
                70000,
                {"start": "2026-09-01", "end": "2026-11-30"},
                as_of_date=AS_OF,
            )

    def test_negative_cargo_quantity(self):
        with self.assertRaises(ValidationError):
            validate_request(
                "Newcastle",
                "Paradip",
                "Coal",
                -500,
                {"start": "2026-09-01", "end": "2026-11-30"},
                as_of_date=AS_OF,
            )

    def test_cargo_quantity_out_of_range(self):
        with self.assertRaises(ValidationError):
            validate_request(
                "Newcastle",
                "Paradip",
                "Coal",
                10_000_000,
                {"start": "2026-09-01", "end": "2026-11-30"},
                as_of_date=AS_OF,
            )

    def test_window_end_before_start(self):
        with self.assertRaises(ValidationError):
            parse_shipping_window({"start": "2026-11-01", "end": "2026-09-01"})

    def test_window_entirely_in_past(self):
        with self.assertRaises(ValidationError):
            validate_request(
                "Newcastle",
                "Paradip",
                "Coal",
                70000,
                {"start": "2020-01-01", "end": "2020-02-01"},
                as_of_date=AS_OF,
            )

    def test_same_origin_and_destination(self):
        with self.assertRaises(ValidationError):
            validate_request(
                "Newcastle",
                "Newcastle",
                "Coal",
                70000,
                {"start": "2026-09-01", "end": "2026-11-30"},
                as_of_date=AS_OF,
            )


class TestEnrichmentFallbacks(unittest.TestCase):
    """These construct small synthetic tables to force the fallback paths
    that the real (fully-connected) dataset never naturally exercises."""

    def test_route_exact_match(self):
        routes = pd.DataFrame(
            [
                {
                    "origin_port": "Newcastle",
                    "destination_port": "Paradip",
                    "distance_nm": 6200.0,
                    "transit_days": 20.0,
                    "typical_vessel_type": "Panamax",
                },
            ]
        )
        dist, transit, source = _route_distance_transit("Newcastle", "Paradip", routes)
        self.assertEqual(source, "exact_route_match")
        self.assertEqual(dist, 6200.0)

    def test_route_fallback_same_origin(self):
        routes = pd.DataFrame(
            [
                {
                    "origin_port": "Newcastle",
                    "destination_port": "Vizag",
                    "distance_nm": 6300.0,
                    "transit_days": 20.2,
                    "typical_vessel_type": "Panamax",
                },
            ]
        )
        dist, transit, source = _route_distance_transit("Newcastle", "Paradip", routes)
        self.assertEqual(source, "same_origin_average")
        self.assertEqual(dist, 6300.0)

    def test_route_fallback_global(self):
        routes = pd.DataFrame(
            [
                {
                    "origin_port": "Beira",
                    "destination_port": "Vizag",
                    "distance_nm": 3000.0,
                    "transit_days": 9.6,
                    "typical_vessel_type": "Supramax",
                },
            ]
        )
        dist, transit, source = _route_distance_transit("Newcastle", "Paradip", routes)
        self.assertEqual(source, "global_average")
        self.assertEqual(dist, 3000.0)

    def test_cargo_stowage_exact_match(self):
        cargo_types = pd.DataFrame(
            [
                {
                    "cargo_type": "Coal",
                    "stowage_factor_m3_per_ton": 1.25,
                    "density_class": "Medium",
                    "rate_index": 1.0,
                },
                {
                    "cargo_type": "Grain",
                    "stowage_factor_m3_per_ton": 1.40,
                    "density_class": "Low",
                    "rate_index": 1.2,
                },
            ]
        )
        factor, source = _cargo_stowage_factor("Coal", cargo_types)
        self.assertEqual(source, "exact_cargo_match")
        self.assertEqual(factor, 1.25)

    def test_cargo_stowage_unknown_falls_back_to_average(self):
        cargo_types = pd.DataFrame(
            [
                {
                    "cargo_type": "Coal",
                    "stowage_factor_m3_per_ton": 1.00,
                    "density_class": "Medium",
                    "rate_index": 1.0,
                },
                {
                    "cargo_type": "Grain",
                    "stowage_factor_m3_per_ton": 2.00,
                    "density_class": "Low",
                    "rate_index": 1.2,
                },
            ]
        )
        factor, source = _cargo_stowage_factor("Unknown", cargo_types)
        self.assertEqual(source, "global_cargo_average_fallback")
        self.assertAlmostEqual(factor, 1.5, places=2)

    def test_matching_history_exact_route_cargo(self):
        route_freight = pd.DataFrame(
            {
                "origin_port": ["Newcastle"] * 3,
                "destination_port": ["Paradip"] * 3,
                "cargo_type": ["Coal"] * 3,
                "date": pd.to_datetime(["2026-06-01", "2026-06-08", "2026-06-15"]),
                TARGET_COLUMN: [20.0, 22.0, 24.0],
            }
        )
        hist, source = _matching_history(
            route_freight, "Newcastle", "Paradip", "Coal", AS_OF
        )
        self.assertEqual(source, "exact_route_cargo_match")
        self.assertEqual(len(hist), 3)

    def test_matching_history_falls_back_same_origin_cargo(self):
        # No Newcastle->Paradip Iron Ore rows, but Newcastle->Vizag Iron Ore exists
        route_freight = pd.DataFrame(
            {
                "origin_port": ["Newcastle", "Newcastle", "Newcastle"],
                "destination_port": ["Vizag", "Vizag", "Paradip"],
                "cargo_type": ["Iron Ore", "Iron Ore", "Coal"],
                "date": pd.to_datetime(["2026-06-01", "2026-06-08", "2026-06-15"]),
                TARGET_COLUMN: [30.0, 32.0, 20.0],
            }
        )
        hist, source = _matching_history(
            route_freight, "Newcastle", "Paradip", "Iron Ore", AS_OF
        )
        self.assertEqual(source, "same_origin_cargo_match")
        self.assertEqual(len(hist), 2)

    def test_matching_history_falls_back_same_route_any_cargo(self):
        route_freight = pd.DataFrame(
            {
                "origin_port": ["Newcastle"],
                "destination_port": ["Paradip"],
                "cargo_type": ["Coal"],
                "date": pd.to_datetime(["2026-06-01"]),
                TARGET_COLUMN: [20.0],
            }
        )
        # requesting "Bauxite" on a route that only has Coal history
        hist, source = _matching_history(
            route_freight, "Newcastle", "Paradip", "Bauxite", AS_OF
        )
        self.assertEqual(source, "same_route_any_cargo_fallback")
        self.assertEqual(len(hist), 1)

    def test_matching_history_global_fallback_never_random(self):
        route_freight = pd.DataFrame(
            {
                "origin_port": ["Beira"],
                "destination_port": ["Vizag"],
                "cargo_type": ["Coal"],
                "date": pd.to_datetime(["2026-06-01"]),
                TARGET_COLUMN: [15.0],
            }
        )
        hist, source = _matching_history(
            route_freight, "Newcastle", "Paradip", "Grain", AS_OF
        )
        self.assertEqual(source, "global_history_fallback")
        self.assertEqual(
            len(hist), 1
        )  # deterministically returns the only row available, not a random pick

    def test_multiple_matching_rows_are_aggregated(self):
        route_freight = pd.DataFrame(
            {
                "origin_port": ["Newcastle"] * 4,
                "destination_port": ["Paradip"] * 4,
                "cargo_type": ["Coal"] * 4,
                "date": pd.to_datetime(
                    ["2026-06-01", "2026-06-08", "2026-06-15", "2026-06-22"]
                ),
                TARGET_COLUMN: [20.0, 22.0, 24.0, 26.0],
            }
        )
        avg, source = _seasonal_average(route_freight, target_month=6)
        self.assertEqual(source, "matched_history_same_month")
        self.assertAlmostEqual(
            avg, 23.0, places=2
        )  # mean of 4 matching rows, not a single row

    def test_seasonal_fallback_no_matching_month(self):
        hist = pd.DataFrame(
            {
                "date": pd.to_datetime(["2026-03-01"]),
                TARGET_COLUMN: [12.0],
            }
        )
        avg, source = _seasonal_average(hist, target_month=9)
        self.assertEqual(source, "matched_history_overall_average")
        self.assertEqual(avg, 12.0)

    def test_seasonal_no_history_at_all(self):
        hist = pd.DataFrame(
            {"date": pd.to_datetime([]), TARGET_COLUMN: pd.Series(dtype=float)}
        )
        avg, source = _seasonal_average(hist, target_month=9)
        self.assertIsNone(avg)
        self.assertEqual(source, "no_history_available")

    def test_market_projection_uses_only_past_data(self):
        market = pd.DataFrame(
            {
                "date": pd.date_range("2026-06-01", periods=90, freq="D"),
                "bunker_price": np.linspace(500, 590, 90),  # clear upward trend
                "commodity_price": np.full(90, 100.0),
                "baltic_index": np.full(90, 1000.0),
                "supply_indicator": np.full(90, 0.5),
                "demand_indicator": np.full(90, 0.5),
            }
        )
        as_of = market.date.max()
        target = as_of + pd.Timedelta(days=30)
        projected = _project_market_features(market, as_of, target)
        # bunker_price is trending up ~1/day -> 30 days ahead should project higher
        self.assertGreater(projected["bunker_price"], market.bunker_price.iloc[-1])
        # indicators must stay within [0, 1]
        self.assertTrue(0.0 <= projected["supply_indicator"] <= 1.0)

    def test_build_feature_records_real_data(self):
        req = validate_request(
            "Newcastle",
            "Paradip",
            "Coal",
            70000,
            {"start": "2026-09-01", "end": "2026-11-30"},
            as_of_date=AS_OF,
        )
        records = build_feature_records(req, AS_OF)
        self.assertEqual(len(records), 3)  # Sep, Oct, Nov
        self.assertFalse(
            records[
                [
                    "distance_nm",
                    "lag_short_avg_rate",
                    "seasonal_avg_rate",
                    "cargo_stowage_factor",
                ]
            ]
            .isnull()
            .any()
            .any()
        )
        self.assertTrue((records["cargo_type"] == "Coal").all())


class TestFeasibility(unittest.TestCase):
    def test_multiple_feasible_vessels(self):
        results = evaluate_feasibility("Newcastle", "Paradip", 30000, "Coal")
        feasible = [r.vessel_type for r in results if r.feasible]
        self.assertIn("Handysize", feasible)
        self.assertGreaterEqual(len(feasible), 2)

    def test_infeasible_due_to_capacity(self):
        results = evaluate_feasibility("Newcastle", "Paradip", 70000, "Coal")
        handysize = [r for r in results if r.vessel_type == "Handysize"][0]
        self.assertFalse(handysize.feasible)
        self.assertTrue(
            any("capacity" in reason.lower() for reason in handysize.rejection_reasons)
        )

    def test_infeasible_due_to_draft_shallow_port(self):
        results = evaluate_feasibility("Newcastle", "Haldia", 20000, "Coal")
        capesize = [r for r in results if r.vessel_type == "Capesize"][0]
        self.assertFalse(capesize.feasible)
        self.assertTrue(
            any("draft" in reason.lower() for reason in capesize.rejection_reasons)
        )

    def test_all_vessels_infeasible_extreme_cargo(self):
        results = evaluate_feasibility("Newcastle", "Paradip", 250000, "Coal")
        self.assertTrue(all(not r.feasible for r in results))

    def test_cubic_capacity_constraint_bites_independently_of_dwt(self):
        """
        Grain is bulky (low density): Panamax DWT=75,000t but grain_capacity
        only supports ~68,571t of Grain. 72,000t of Grain is within DWT but
        must be rejected on cubic/grain-capacity grounds — this proves
        cargo_type meaningfully drives feasibility, not just DWT.
        """
        results = evaluate_feasibility("Norfolk", "Vizag", 72000, "Grain")
        panamax = [r for r in results if r.vessel_type == "Panamax"][0]
        self.assertFalse(panamax.feasible)
        self.assertTrue(
            any("cubic" in reason.lower() for reason in panamax.rejection_reasons)
        )
        self.assertFalse(
            any("deadweight" in reason.lower() for reason in panamax.rejection_reasons)
        )

    def test_dense_cargo_easier_on_cubic_capacity(self):
        """Iron Ore is dense: the same tonnage that fails cubic capacity as
        Grain should pass as Iron Ore on the same vessel."""
        grain_results = evaluate_feasibility("Norfolk", "Vizag", 72000, "Grain")
        iron_ore_results = evaluate_feasibility(
            "Newcastle", "Paradip", 72000, "Iron Ore"
        )
        panamax_grain = [r for r in grain_results if r.vessel_type == "Panamax"][0]
        panamax_iron = [r for r in iron_ore_results if r.vessel_type == "Panamax"][0]
        self.assertFalse(panamax_grain.feasible)
        self.assertTrue(panamax_iron.feasible)


class TestRisk(unittest.TestCase):
    def test_classify_thresholds(self):
        self.assertEqual(classify(0.1), "LOW")
        self.assertEqual(classify(0.5), "MEDIUM")
        self.assertEqual(classify(0.9), "HIGH")

    def test_high_congestion_raises_port_risk(self):
        low = assess_risk(
            "Newcastle", "Gopalpur", "Coal", "Panamax", 9, 20.0, 1.0, 1.0, 2.0, True
        )
        high = assess_risk(
            "Newcastle", "Haldia", "Coal", "Panamax", 9, 20.0, 1.0, 1.0, 2.0, True
        )
        self.assertGreater(high.port_risk_score, low.port_risk_score)

    def test_no_employment_raises_operational_risk(self):
        with_employment = assess_risk(
            "Newcastle", "Paradip", "Coal", "Panamax", 6, 20.0, 1.0, 1.0, 2.0, True
        )
        without_employment = assess_risk(
            "Newcastle", "Paradip", "Coal", "Panamax", 6, 20.0, 1.0, 1.0, 2.0, False
        )
        self.assertGreater(
            without_employment.operational_risk_score,
            with_employment.operational_risk_score,
        )

    def test_disruption_probability_is_incorporated(self):
        """
        Previously disruption_probability existed in weather_risk.csv but
        was never used. Verify the weather_risk component actually changes
        when disruption_probability differs, holding weather_risk_index
        artificially fixed via monkeypatched data.
        """
        weather_low = pd.DataFrame(
            {
                "location": ["Paradip"] * 2,
                "date": pd.to_datetime(["2026-06-01", "2026-06-08"]),
                "weather_risk_index": [0.2, 0.2],
                "disruption_probability": [0.05, 0.05],
            }
        )
        weather_high = pd.DataFrame(
            {
                "location": ["Paradip"] * 2,
                "date": pd.to_datetime(["2026-06-01", "2026-06-08"]),
                "weather_risk_index": [0.2, 0.2],
                "disruption_probability": [0.9, 0.9],
            }
        )

        base_data = get_data()
        low_data = replace(base_data, weather=weather_low)
        high_data = replace(base_data, weather=weather_high)

        r_low = assess_risk(
            "Newcastle",
            "Paradip",
            "Coal",
            "Panamax",
            6,
            20.0,
            1.0,
            1.0,
            2.0,
            True,
            data=low_data,
        )
        r_high = assess_risk(
            "Newcastle",
            "Paradip",
            "Coal",
            "Panamax",
            6,
            20.0,
            1.0,
            1.0,
            2.0,
            True,
            data=high_data,
        )

        self.assertGreater(r_high.weather_risk_score, r_low.weather_risk_score)


class TestIdleDeadheading(unittest.TestCase):
    def test_known_vessel_port_combo(self):
        result = assess_idle_deadheading("Panamax", "Paradip")
        self.assertEqual(result.vessel_type, "Panamax")
        self.assertGreaterEqual(result.estimated_idle_days, 0)

    def test_fallback_for_unknown_combo_not_random(self):
        ops = pd.DataFrame(
            {
                "vessel_type": ["Panamax", "Panamax", "Supramax"],
                "port": ["Paradip", "Vizag", "Paradip"],
                "expected_turnaround_days": [3.0, 4.0, 2.5],
                "next_employment_available": [True, False, True],
                "ballast_distance_nm": [300.0, 500.0, 200.0],
                "estimated_idle_days": [1.0, 2.0, 0.5],
            }
        )
        result = assess_idle_deadheading("Panamax", "Gopalpur", ops)
        self.assertAlmostEqual(result.expected_turnaround_days, 3.5, places=2)


class TestOptimisationAndRecommendation(unittest.TestCase):
    def test_ranking_is_not_simply_cheapest(self):
        req = validate_request(
            "Newcastle",
            "Paradip",
            "Coal",
            70000,
            {"start": "2026-09-01", "end": "2026-11-30"},
            as_of_date=AS_OF,
        )
        from pipeline.enrichment import build_feature_records
        from models.forecasting.inference import ForecastingModel

        records = build_feature_records(req, AS_OF)
        model = ForecastingModel()
        forecast_df = model.predict(records)
        ranked = generate_ranked_options(req, forecast_df)
        self.assertGreater(len(ranked), 0)
        best_by_score = max(ranked, key=lambda o: o.overall_score)
        self.assertEqual(ranked[0].vessel_type, best_by_score.vessel_type)
        self.assertEqual(ranked[0].forecast_date, best_by_score.forecast_date)

    def test_infeasible_request_returns_no_ranked_options(self):
        req = validate_request(
            "Newcastle",
            "Haldia",
            "Coal",
            240000,
            {"start": "2026-09-01", "end": "2026-10-31"},
            as_of_date=AS_OF,
        )
        from pipeline.enrichment import build_feature_records
        from models.forecasting.inference import ForecastingModel

        records = build_feature_records(req, AS_OF)
        model = ForecastingModel()
        forecast_df = model.predict(records)
        ranked = generate_ranked_options(req, forecast_df)
        self.assertEqual(ranked, [])

    def test_recommendation_structure_when_infeasible(self):
        req = validate_request(
            "Newcastle",
            "Haldia",
            "Coal",
            240000,
            {"start": "2026-09-01", "end": "2026-10-31"},
            as_of_date=AS_OF,
        )
        feasibility_results = evaluate_feasibility(
            req.origin_port, req.destination_port, req.cargo_quantity, req.cargo_type
        )
        rec = build_recommendation(req, [], feasibility_results, AS_OF)
        self.assertEqual(rec.recommended, {})
        self.assertTrue(len(rec.notes) > 0)

    def test_cargo_type_changes_the_feasible_set(self):
        """Same route/tonnage, different cargo_type -> different feasible
        vessel set, proving cargo_type flows all the way through."""
        req_grain = validate_request(
            "Norfolk",
            "Vizag",
            "Grain",
            72000,
            {"start": "2026-09-01", "end": "2026-09-30"},
            as_of_date=AS_OF,
        )
        req_coal = validate_request(
            "Norfolk",
            "Vizag",
            "Coal",
            72000,
            {"start": "2026-09-01", "end": "2026-09-30"},
            as_of_date=AS_OF,
        )
        from pipeline.enrichment import build_feature_records
        from models.forecasting.inference import ForecastingModel

        model = ForecastingModel()

        ranked_grain = generate_ranked_options(
            req_grain, model.predict(build_feature_records(req_grain, AS_OF))
        )
        ranked_coal = generate_ranked_options(
            req_coal, model.predict(build_feature_records(req_coal, AS_OF))
        )
        grain_vessels = {o.vessel_type for o in ranked_grain}
        coal_vessels = {o.vessel_type for o in ranked_coal}
        self.assertNotIn(
            "Panamax", grain_vessels
        )  # rejected on cubic capacity for Grain
        # Coal at the same tonnage should still allow Panamax (denser cargo)
        self.assertTrue("Panamax" in coal_vessels or "Capesize" in coal_vessels)


class TestLeakage(unittest.TestCase):
    def test_lag_features_never_include_current_row(self):
        df = pd.DataFrame(
            {
                "origin_port": ["A"] * 5,
                "destination_port": ["B"] * 5,
                "cargo_type": ["Coal"] * 5,
                "date": pd.to_datetime(
                    [
                        "2026-01-01",
                        "2026-01-08",
                        "2026-01-15",
                        "2026-01-22",
                        "2026-01-29",
                    ]
                ),
                TARGET_COLUMN: [10.0, 100.0, 10.0, 100.0, 10.0],
            }
        )
        out = add_leakage_safe_lag_features(df.copy(), lag_short=2, lag_long=4)
        self.assertTrue(pd.isna(out.iloc[0]["lag_short_avg_rate"]))
        self.assertAlmostEqual(out.iloc[1]["lag_short_avg_rate"], 10.0, places=6)

    def test_lag_features_do_not_mix_cargo_types(self):
        """A route's Coal history must not leak into its Iron Ore lag
        feature — they are tracked as separate series."""
        df = pd.DataFrame(
            {
                "origin_port": ["A"] * 4,
                "destination_port": ["B"] * 4,
                "cargo_type": ["Coal", "Iron Ore", "Coal", "Iron Ore"],
                "date": pd.to_datetime(
                    ["2026-01-01", "2026-01-01", "2026-01-08", "2026-01-08"]
                ),
                TARGET_COLUMN: [20.0, 5.0, 22.0, 5.5],
            }
        )
        out = add_leakage_safe_lag_features(df.copy(), lag_short=2, lag_long=4)
        coal_row2 = out[(out.cargo_type == "Coal") & (out.date == "2026-01-08")].iloc[0]
        # Coal's lag must reflect only the prior Coal observation (20.0),
        # never the Iron Ore observation (5.0) from the same date.
        self.assertAlmostEqual(coal_row2["lag_short_avg_rate"], 20.0, places=6)

    def test_seasonal_feature_never_includes_current_row(self):
        df = pd.DataFrame(
            {
                "origin_port": ["A"] * 3,
                "destination_port": ["B"] * 3,
                "cargo_type": ["Coal"] * 3,
                "date": pd.to_datetime(["2024-06-01", "2025-06-01", "2026-06-01"]),
                TARGET_COLUMN: [10.0, 20.0, 999.0],
            }
        )
        out = add_leakage_safe_seasonal_feature(df.copy())
        self.assertAlmostEqual(out.iloc[2]["seasonal_avg_rate"], 15.0, places=6)

    def test_market_projection_never_uses_future_rows(self):
        market = pd.DataFrame(
            {
                "date": pd.date_range("2026-01-01", periods=120, freq="D"),
                "bunker_price": np.concatenate(
                    [np.linspace(500, 550, 100), np.full(20, 999999.0)]
                ),
                "commodity_price": np.full(120, 100.0),
                "baltic_index": np.full(120, 1000.0),
                "supply_indicator": np.full(120, 0.5),
                "demand_indicator": np.full(120, 0.5),
            }
        )
        as_of = market.date.iloc[99]  # cut off BEFORE the future spike rows
        target = as_of + pd.Timedelta(days=20)
        projected = _project_market_features(market, as_of, target)
        # If future rows leaked in, projected bunker_price would be ~999999
        self.assertLess(projected["bunker_price"], 1000)

    def test_training_split_is_chronological_not_shuffled(self):
        from models.forecasting.train_model import chronological_split

        freight, market, routes, cargo_types = load_base_tables(DATA_DIR)
        df = route_level_freight(freight).sort_values("date")
        extra_cols = {
            c: 0
            for c in [
                "distance_nm",
                "transit_days",
                "month_sin",
                "month_cos",
                "bunker_price",
                "commodity_price",
                "baltic_index",
                "supply_indicator",
                "demand_indicator",
                "cargo_stowage_factor",
                "lag_short_avg_rate",
                "lag_long_avg_rate",
                "seasonal_avg_rate",
            ]
        }
        train, val, test = chronological_split(df.assign(**extra_cols))
        self.assertTrue(train.date.max() <= val.date.min())
        self.assertTrue(val.date.max() <= test.date.min())


class TestEndToEnd(unittest.TestCase):
    def test_full_pipeline_runs_and_returns_recommendation(self):
        rec = run_recommendation.run_pipeline(
            origin_port="Newcastle",
            destination_port="Paradip",
            cargo_type="Coal",
            cargo_quantity=70000,
            shipping_window={"start": "2026-09-01", "end": "2026-11-30"},
            verbose=False,
        )
        self.assertIn("vessel_type", rec.recommended)
        self.assertIn(rec.recommended["vessel_type"], ["Panamax", "Capesize"])
        self.assertGreaterEqual(len(rec.alternatives), 1)

    def test_full_pipeline_different_route_and_cargo(self):
        rec = run_recommendation.run_pipeline(
            origin_port="Samarinda",
            destination_port="Gopalpur",
            cargo_type="Bauxite",
            cargo_quantity=25000,
            shipping_window={"start": "2026-09-01", "end": "2026-09-30"},
            verbose=False,
        )
        self.assertIn("vessel_type", rec.recommended)

    def test_full_pipeline_iron_ore_dense_cargo(self):
        rec = run_recommendation.run_pipeline(
            origin_port="Newcastle",
            destination_port="Paradip",
            cargo_type="Iron Ore",
            cargo_quantity=72000,
            shipping_window={"start": "2026-09-01", "end": "2026-09-30"},
            verbose=False,
        )
        self.assertIn("vessel_type", rec.recommended)


if __name__ == "__main__":
    unittest.main(verbosity=2)
