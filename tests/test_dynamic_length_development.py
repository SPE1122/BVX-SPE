"""Development-only tests: 50 short 1,200 × 1,000 mm units.

The original planner and the existing 2×2 four-zone mode must not be
modified by the dynamic-length experiment.
"""
import unittest
import pandas as pd
import bvx_auswertung_streamlit as original
import verladeplanung_entwicklung as development
from loading_dynamic_length import calculate_dynamic_longitudinal
from test_flexible_loading_integration import make_platform


class DevelopmentLongitudinalTests(unittest.TestCase):
    def test_short_50_units_use_seven_positions_on_each_side(self):
        deck = make_platform(width=2500).iloc[0].copy()
        deck["Pritsche"] = "F01 Anhänger"
        deck["Länge_mm"] = 7600.
        deck["Einlage_zwischen_Lagen_mm"] = 40.
        deck["Kantholz_erste_Lage_mm"] = 80.
        units = pd.DataFrame([
            {
                "Einheit_ID": f"E{i:02d}", "Bauteile": f"E{i:02d}",
                "Typ": "Bauteil", "Anzahl_Bauteile": 1,
                "Länge_mm": 1000., "Breite_mm": 1200.,
                "Höhe_mm": 140., "Gewicht_kg": 90.,
            }
            for i in range(50)
        ])
        rows, summary, msg = calculate_dynamic_longitudinal(
            units, deck,
            init_platform_state=development.init_platform_state,
            can_place_stable=development.can_place_stable,
            commit_place=development.commit_place,
            find_geometry_conflicts=development.find_geometry_conflicts,
            support_chain_issues=development._pinned_manual_support_chain_issues,
            physical_conflicts=development._pinned_manual_physical_conflicts,
            recompute_summary=development.recompute_summary_from_placements,
            base_default=80., layer_default=40., gap_default=100.,
            min_support_ratio=.35, prevent_wide_on_narrow=True,
            max_unsupported_length_mm=0., max_unsupported_side_mm=0.,
            max_unsupported_length_percent=0., max_unsupported_side_percent=0.,
        )
        self.assertFalse(rows.empty, msg)
        real = rows.loc[rows['Typ'].eq('Bauteil')]
        self.assertEqual(len(real), 50)
        self.assertEqual(real['Einheit_ID'].nunique(), 50)
        self.assertEqual(len(real[['X_mm', 'Y_mm']].drop_duplicates()), 14)
        self.assertEqual(real['X_mm'].nunique(), 7)
        self.assertEqual(real['Y_mm'].nunique(), 2)
        self.assertEqual(int(real.groupby(['X_mm','Y_mm']).size().max()), 4)
        self.assertTrue(development.find_geometry_conflicts(rows, pd.DataFrame([deck])).empty)
        self.assertTrue(development._pinned_manual_physical_conflicts(rows).empty)
        self.assertTrue(development._pinned_manual_support_chain_issues(rows, pd.DataFrame([deck])).empty)

    def _run_variable_case(self, sizes, *, width=2500.):
        deck = make_platform(width=width).iloc[0].copy()
        deck["Pritsche"] = "F01 Anhänger"
        deck["Länge_mm"] = 7600.
        deck["Einlage_allgemein_mm"] = 0.
        units = pd.DataFrame([
            {
                "Einheit_ID": f"M{i:02d}", "Bauteile": f"M{i:02d}",
                "Typ": "Bauteil", "Anzahl_Bauteile": 1,
                "Länge_mm": float(length), "Breite_mm": float(breadth),
                "Höhe_mm": 140., "Gewicht_kg": 90.,
            }
            for i, (length, breadth) in enumerate(sizes)
        ])
        return deck, units, calculate_dynamic_longitudinal(
            units, deck,
            init_platform_state=development.init_platform_state,
            can_place_stable=development.can_place_stable,
            commit_place=development.commit_place,
            find_geometry_conflicts=development.find_geometry_conflicts,
            support_chain_issues=development._pinned_manual_support_chain_issues,
            physical_conflicts=development._pinned_manual_physical_conflicts,
            recompute_summary=development.recompute_summary_from_placements,
            base_default=80., layer_default=40., gap_default=100.,
            min_support_ratio=.35, prevent_wide_on_narrow=True,
            max_unsupported_length_mm=0., max_unsupported_side_mm=0.,
            max_unsupported_length_percent=0., max_unsupported_side_percent=0.,
        )

    def test_long_parts_no_longer_require_two_longitudinal_positions(self):
        deck, units, (rows, summary, msg) = self._run_variable_case(
            [(4480, 1200), (4480, 1200), (4480, 1200), (4480, 1200)]
        )
        self.assertFalse(rows.empty, msg)
        self.assertEqual(rows["Einheit_ID"].nunique(), 4)
        self.assertTrue(development._pinned_manual_support_chain_issues(
            rows, pd.DataFrame([deck])).empty)

    def test_mixed_lengths_and_widths_keep_all_parts_and_safety(self):
        sizes = [
            (3600, 1200), (3500, 1150), (1200, 900),
            (1100, 1200), (2000, 1000), (1900, 1150),
            (1000, 600), (1000, 600), (800, 850), (800, 1100),
        ]
        deck, units, (rows, summary, msg) = self._run_variable_case(sizes)
        self.assertFalse(rows.empty, msg)
        self.assertEqual(sorted(rows["Einheit_ID"].astype(str)),
                         sorted(units["Einheit_ID"].astype(str)))
        self.assertTrue(development.find_geometry_conflicts(
            rows, pd.DataFrame([deck])).empty)
        self.assertTrue(development._pinned_manual_support_chain_issues(
            rows, pd.DataFrame([deck])).empty)
        self.assertTrue(development._pinned_manual_physical_conflicts(rows).empty)

    def test_unplaceable_wide_part_does_not_bypass_checks(self):
        deck, units, (rows, summary, msg) = self._run_variable_case(
            [(7800, 2800), (1000, 1200)]
        )
        self.assertTrue(rows.empty)
        self.assertIn("passen nicht", msg)

    def test_original_and_development_loaders_are_distinct_functions(self):
        self.assertIsNot(original.create_variant_a_loading_plan,
                         development.create_variant_a_loading_plan)
        self.assertNotIn('dynamic_length_compare',
                         original.create_variant_a_loading_plan.__wrapped__.__code__.co_varnames
                         if hasattr(original.create_variant_a_loading_plan, '__wrapped__')
                         else original.create_variant_a_loading_plan.__code__.co_varnames)
        self.assertIn('Dynamische Längsverladung',
                      development.render_loading_module.__code__.co_consts.__repr__())


if __name__ == "__main__":
    unittest.main()
