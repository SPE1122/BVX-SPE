"""Optional 'Nach Fläche verladen' must affect dynamic loading, not be ignored.

An existing, proven loading layout is always kept if optional search cannot
improve it safely; original and independent four-zone modes are untouched.
"""
import unittest
from unittest.mock import patch
from pathlib import Path
import pandas as pd

import verladeplanung_entwicklung as app
from loading_dynamic_upper import distribute_short_parts_on_lower_surfaces
from test_hybrid_compact_development import reference_case


def make_plan(area_enabled):
    parts, options, platforms, standards = reference_case()
    return app.create_variant_a_loading_plan(
        parts, options, platforms, standards,
        allow_beside=True, allow_stack=True, allow_rotation=False,
        center_geometric=True, max_fuhren=50,
        use_bundles=False, max_bundle_weight=2500.,
        bundle_spacer_height=40., general_spacer_height=0.,
        same_height=True, same_width=False, same_quality=False,
        same_profile=False, label_attr="Bauteilnummer",
        same_attrs=["Höhe_mm"], bundle_order_flex_percent=0.,
        prevent_wide_on_narrow=True, min_support_width_ratio=.35,
        max_unsupported_length_percent=0.,
        max_unsupported_side_percent=0.,
        fuhre_split_attr="Aus", fill_remainder_next_group=False,
        prefer_stable_option=True, dynamic_length_compare=True,
        enable_area_search=area_enabled, prefer_support_quality=True,
        enable_multilayer_compaction=False, avoid_unnecessary_overhang=False,
    )


class OptionalDynamicSurfaceSearchTests(unittest.TestCase):
    def test_optional_search_flag_reaches_upper_layer_and_validates_36_parts(self):
        with patch(
            "loading_dynamic_upper.distribute_short_parts_on_lower_surfaces",
            wraps=distribute_short_parts_on_lower_surfaces,
        ) as disabled:
            base,_,deck_base,trips_base,units_base=make_plan(False)
        self.assertFalse(disabled.call_args.kwargs["extra_area_search"])
        with patch(
            "loading_dynamic_upper.distribute_short_parts_on_lower_surfaces",
            wraps=distribute_short_parts_on_lower_surfaces,
        ) as enabled:
            extra,_,deck_extra,trips_extra,units_extra=make_plan(True)
        self.assertTrue(enabled.call_args.kwargs["extra_area_search"])
        self.assertEqual(len(base),36)
        self.assertEqual(len(extra),36)
        self.assertEqual(len(trips_extra),len(trips_base))
        self.assertEqual(len(deck_extra),len(deck_base))
        self.assertEqual(sorted(base.Einheit_ID.astype(str)),
                         sorted(extra.Einheit_ID.astype(str)))
        self.assertTrue(app.find_geometry_conflicts(extra,deck_extra).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(extra,deck_extra).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(extra).empty)
        baseline_height=float((base.Z_mm+base["Höhe_mm"]).max())
        area_height=float((extra.Z_mm+extra["Höhe_mm"]).max())
        print("Optional area dynamic height",baseline_height,area_height)
        self.assertLessEqual(area_height,baseline_height+.1)

    def test_removed_hybrid_menu_still_migrates_old_saved_selection(self):
        source=Path(app.__file__).read_text(encoding="utf-8")
        self.assertIn(
            "st.session_state['longitudinal_mode_v137'] = 'Dynamische Längsverladung (Test)'",
            source,
        )
        self.assertNotIn(
            "            'Kombiniert – dynamisch unten, kompakt oben (Test)',\n        ],",
            source,
        )
        self.assertIn(
            "enable_area_search=bool(enable_area_search and not four_zone_compare and allow_beside)",
            source,
        )


if __name__ == "__main__":
    unittest.main()
