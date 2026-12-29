"""Regression replay of anonymized historical loading geometries.

The snapshot stores geometry (not customer documents). Each case is evaluated
against standard and the optional two-lane mode with unchanged piece order.
Known historical safety defects are *reported*, never waived for release.
"""
from __future__ import annotations

import json
from pathlib import Path
import unittest

import pandas as pd
import bvx_auswertung_streamlit as app

FIXTURES = Path(__file__).parent / "fixtures" / "loading_regression_cases.json"


def cases():
    return json.loads(FIXTURES.read_text(encoding="utf-8"))


def inputs(case):
    parts = []
    for i, (length, width, height, weight, rank, pieces) in enumerate(case["rows"], 1):
        parts.append({
            "Index": i, "Stück": int(pieces), "Name": case["id"],
            "Bauteilnummer": f"{case['id']}_{i:03d}",
            "Pak": str(i), "Pak/Unit": str(i), "GES": "Test",
            "Profil": "", "Oberfläche": "", "Qualität": "",
            "Länge_mm": float(length), "Breite_mm": float(width),
            "Höhe_mm": float(height), "Gewicht_kg": float(weight),
            "Volumen_m3": float(length * width * height) / 1e9,
            "Fläche_m2": float(length * width) / 1e6,
            "Nr.PL": int(rank), "PB": "PB1",
        })
    deck = pd.DataFrame([{
        "Fuhrenoption": "Auflieger", "Pritschen_Reihenfolge": 1,
        "Pritschenname": "Auflieger", "Pritsche": "Auflieger",
        "Freigabe": True, "Länge_mm": 7600.0,
        "Breite_mm": float(case["deck_width_mm"]), "Max_Höhe_mm": 2800.0,
        "Max_Gewicht_kg": 20000.0, "Eigengewicht_Pritsche_kg": 0.0,
        "Überhang_hinten_mm": 3500.0, "Überhang_vorne_mm": 500.0,
        "Drehen_90_erlaubt": False, "Runge_aktiv": False,
        "Mindest_Stützbreite_%": 35.0, "Kantholz_erste_Lage_mm": 80.0,
        "Einlage_zwischen_Lagen_mm": 40.0, "Einlage_allgemein_mm": 0.0,
        "Auflager_bei_Verladeplanung_beruecksichtigen": True,
        "Auflager_Strenge": "Nur notwendige Auflager",
    }])
    options = pd.DataFrame([{
        "Freigegeben": True, "Priorität": 1, "Fuhrenoption": "Auflieger",
        "Wiederholen_bis_alles_verladen": True,
    }])
    standards = {
        "Standard_Kantholz_erste_Lage": 80.0,
        "Standard_Einlage_zwischen_Lagen": 40.0,
        "Standard_Einlage_allgemein": 0.0,
        "Längenversatz_je_Lage": 100.0,
    }
    return pd.DataFrame(parts), options, deck, standards


def replay(case, alternative):
    parts, options, decks, standards = inputs(case)
    result = app.create_variant_a_loading_plan(
        parts, options, decks, standards,
        allow_beside=True, allow_stack=True, allow_rotation=False,
        use_bundles=False, min_support_width_ratio=0.35,
        flexible_lane_compare=alternative,
        flexible_width_compare=alternative,
        prefer_side_balance=alternative,
    )
    placements, summary, platforms, trips, units = result
    real = placements.loc[
        placements["Typ"].apply(app._is_real_load_type_value)
        & placements["Pritsche"].astype(str).ne("NICHT VERLADEN")
    ].copy()
    expected = int(parts["Stück"].sum())
    loaded = int(pd.to_numeric(real["Anzahl_Bauteile"], errors="coerce").fillna(1).sum())
    geometry = len(app.find_geometry_conflicts(placements, platforms))
    supports = len(app._pinned_manual_support_chain_issues(placements, platforms))
    physical = len(app._pinned_manual_physical_conflicts(placements))
    heights = (
        pd.to_numeric(real["Z_mm"], errors="coerce")
        + pd.to_numeric(real["Höhe_mm"], errors="coerce")
    ) if not real.empty else pd.Series(dtype=float)
    sp = [
        abs(app.safe_number(app._load_center_of_gravity_values_for_platform(
            placements, deck
        ).get("Schwerpunkt_Abstand_X_mm")))
        for _, deck in platforms.iterrows()
    ]
    return {
        "case": case["id"], "mode": "two_lane" if alternative else "standard",
        "expected_piece_count": expected, "loaded_piece_count": loaded,
        "trips": len(trips), "platforms": len(platforms),
        "geometry_conflicts": geometry, "support_chain_issues": supports,
        "physical_collisions": physical,
        "max_height_mm": round(float(heights.max()), 1) if not heights.empty else None,
        "max_sp_deviation_mm": round(max(sp), 1) if sp else None,
    }


class HistoricLoadingRegressions(unittest.TestCase):
    def test_no_missing_pieces_in_both_modes(self):
        for case in cases():
            for alternative in (False, True):
                with self.subTest(case=case["id"], alternative=alternative):
                    measurement = replay(case, alternative)
                    self.assertEqual(
                        measurement["expected_piece_count"],
                        measurement["loaded_piece_count"],
                        measurement,
                    )
                    self.assertLessEqual(measurement["trips"], case["reference"]["max_fuhren"], measurement)
                    self.assertLessEqual(measurement["platforms"], case["reference"]["max_pritschen"], measurement)

    def test_absolute_safety_gate(self):
        # A known historical defect must not be normalized as a passing baseline.
        for case in cases():
            for alternative in (False, True):
                with self.subTest(case=case["id"], alternative=alternative):
                    result = replay(case, alternative)
                    self.assertEqual(result["geometry_conflicts"], 0, result)
                    self.assertEqual(result["support_chain_issues"], 0, result)
                    self.assertEqual(result["physical_collisions"], 0, result)


if __name__ == "__main__":
    unittest.main()
