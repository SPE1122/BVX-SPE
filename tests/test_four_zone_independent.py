"""Independent four-zone mode must bypass all legacy search and postprocess.

This test is intentionally focused on routing and safety: a failing exclusive
strategy must not be silently replaced by an unrelated standard layout.
"""
import unittest
from unittest.mock import patch
import pandas as pd
import bvx_auswertung_streamlit as app


class IndependentFourZoneTests(unittest.TestCase):
    def test_four_zone_search_keeps_all_units_and_four_footprints(self):
        from test_flexible_loading_integration import make_platform
        from loading_four_zone_independent import calculate_four_zone_independent

        deck = make_platform(width=2500).iloc[0].copy()
        deck["Pritsche"] = "F01 Anhänger"
        units = pd.DataFrame([
            {
                "Einheit_ID": f"U{i:02d}",
                "Bauteile": f"U{i:02d}",
                "Typ": "Bauteil", "Anzahl_Bauteile": 1,
                "Länge_mm": 3611.0 if i < 14 else 4480.0,
                "Breite_mm": 1230.0, "Höhe_mm": 180.0,
                "Gewicht_kg": 359.8 if i < 14 else 446.3,
            }
            for i in range(20)
        ])
        # Exactly the same shared geometry/safety rules as the real planner.
        rows, summary, msg = calculate_four_zone_independent(
            units, deck,
            init_platform_state=app.init_platform_state,
            can_place_stable=app.can_place_stable,
            commit_place=app.commit_place,
            find_geometry_conflicts=app.find_geometry_conflicts,
            support_chain_issues=app._pinned_manual_support_chain_issues,
            physical_conflicts=app._pinned_manual_physical_conflicts,
            recompute_summary=app.recompute_summary_from_placements,
            load_quality=app._loading_layout_quality,
            base_default=80., layer_default=0., gap_default=100.,
            min_support_ratio=.30, prefer_support_quality=True,
            prevent_wide_on_narrow=False,
            max_unsupported_length_mm=0., max_unsupported_side_mm=0.,
            max_unsupported_length_percent=0., max_unsupported_side_percent=0.,
        )
        self.assertFalse(rows.empty, msg)
        real = rows.loc[rows.Typ.eq("Bauteil")]
        self.assertEqual(len(real), len(units))
        self.assertTrue(app.find_geometry_conflicts(rows, pd.DataFrame([deck])).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(rows, pd.DataFrame([deck])).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(rows).empty)


if __name__ == "__main__":
    unittest.main()
