"""36-piece real-size regression for flat short upper loads in dynamic mode.

The old algorithm made several tall columns of 1.5m units above long parts.
This test compares the same trip with and without the new postprocessor and
requires a *layered* improvement, not just moving the single highest item.
"""
import unittest
from unittest.mock import patch

import pandas as pd
import verladeplanung_entwicklung as app

from loading_hybrid_compact import _support_ratio
from test_hybrid_compact_development import reference_case


def _plan():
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
        enable_area_search=False, prefer_support_quality=True,
        enable_multilayer_compaction=False, avoid_unnecessary_overhang=False,
    )


class LayeredDynamicTest(unittest.TestCase):
    def test_actual_36_mix_is_lower_and_spread_not_just_one_top_piece(self):
        def unchanged(placements, platforms, units, **kwargs):
            return placements, pd.DataFrame(), []

        with patch(
            "loading_dynamic_upper.distribute_short_parts_on_lower_surfaces",
            side_effect=unchanged,
        ):
            old, _, old_decks, old_trips, old_units = _plan()
        new, summary, new_decks, new_trips, new_units = _plan()
        before = float((old.Z_mm+old["Höhe_mm"]).max())
        after = float((new.Z_mm+new["Höhe_mm"]).max())
        report = new.attrs.get("dynamic_layered_report", [])
        print("DYNAMIC layerwise before/after",before,after,"report",report)

        self.assertEqual(len(old), 36)
        self.assertEqual(len(new), 36)
        self.assertEqual(len(old_trips),1)
        self.assertEqual(len(new_trips),1)
        self.assertEqual(len(new_decks),1)
        self.assertTrue(report, "No upper surfaces were used")
        self.assertGreaterEqual(
            sum(row["Neu verteilte kurze Elemente"] for row in report), 2,
            "Only the previous single-highest-part operation ran"
        )
        self.assertLess(after, before-1.)
        self.assertLessEqual(after, 2060.1)
        self.assertEqual(sorted(old.Einheit_ID.astype(str)),
                         sorted(new.Einheit_ID.astype(str)))

        old_lookup = old.set_index("Einheit_ID")
        new_lookup = new.set_index("Einheit_ID")
        for _, row in old.iterrows():
            # Preserve the foundation and long bearing members.
            if (float(row["Länge_mm"]) >= 3000.
                    or float(row["Z_mm"]) <= 260.1):
                other = new_lookup.loc[row["Einheit_ID"]]
                self.assertEqual(
                    tuple(float(other[x]) for x in ("X_mm","Y_mm","Z_mm")),
                    tuple(float(row[x]) for x in ("X_mm","Y_mm","Z_mm")),
                )
        self.assertTrue(app.find_geometry_conflicts(new,new_decks).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(new).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(new,new_decks).empty)
        a,b = old.to_dict("records"), new.to_dict("records")
        deck = new_decks.iloc[0]
        min_before = min(_support_ratio(a,r,deck,80.) for r in a)
        min_after = min(_support_ratio(b,r,deck,80.) for r in b)
        self.assertGreaterEqual(min_after+1e-4,min_before)

    def test_no_extra_towers_if_no_full_bearing_surface(self):
        from loading_dynamic_upper import distribute_short_parts_on_lower_surfaces
        parts, options, platforms, standards = reference_case()
        with patch(
            "loading_dynamic_upper.distribute_short_parts_on_lower_surfaces",
            side_effect=lambda p,d,u,**k:(p,pd.DataFrame(),[])
        ):
            baseline,_,decks,logs,units=_plan()
        one=baseline.copy()
        # Mandatory real layer inserts -> don't erase required support timber.
        decks=decks.copy()
        decks["Einlage_allgemein_mm"]=40.
        result, summary, report = distribute_short_parts_on_lower_surfaces(
            one,decks,units,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            recompute_summary=app.recompute_summary_from_placements,
        )
        self.assertEqual(report, [])
        self.assertEqual(result.to_json(), baseline.to_json())


if __name__ == "__main__":
    unittest.main()
