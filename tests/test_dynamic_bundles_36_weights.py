"""Real-size 36-part bundle regression, anonymized.

Both uploaded diagnostics use these exact length/width groups (16 short
1230, five 3611x1230, three 1500x1025, five 8000x1200, seven
3611x1025); only max bundle weight changes. The old dynamic planner
lost the last 12 parts at BOTH 1500 and 2500 kg because its X cursor
started at the rear offset, preventing even the first 8000-mm bundle
from fitting a 7600-mm deck with legitimate rear overhang.
"""
import unittest
import pandas as pd
import verladeplanung_entwicklung as app
from test_hybrid_compact_development import reference_case


def bundle_plan(max_bundle_weight, flex):
    parts, options, platforms, standards = reference_case()
    standards["Holzdichte"] = 450.
    return app.create_variant_a_loading_plan(
        parts, options, platforms, standards,
        allow_beside=True, allow_stack=True, allow_rotation=False,
        center_geometric=True, max_fuhren=15,
        use_bundles=True, max_bundle_weight=float(max_bundle_weight),
        bundle_spacer_height=40., general_spacer_height=0.,
        same_height=False, same_width=False, same_quality=False,
        same_profile=False, label_attr="Bauteilnummer",
        same_attrs=[], bundle_order_flex_percent=float(flex),
        prevent_wide_on_narrow=True, min_support_width_ratio=.35,
        max_unsupported_length_percent=0.,
        max_unsupported_side_percent=0.,
        fuhre_split_attr="Aus", fill_remainder_next_group=False,
        prefer_stable_option=True, dynamic_length_compare=True,
        enable_area_search=False, prefer_support_quality=True,
        enable_multilayer_compaction=False, avoid_unnecessary_overhang=False,
    )


class DynamicBundleOrderTests(unittest.TestCase):
    def assert_complete_and_safe(self, outcome, maximum):
        placements, summary, platforms, fuhren, units = outcome
        self.assertEqual(int(units["Anzahl_Bauteile"].sum()),36)
        loaded_units = units[
            units["Pritschenblock"].astype(str).ne("NICHT VERLADEN")
        ]
        loaded_parts=int(loaded_units["Anzahl_Bauteile"].sum())
        unloaded=units[
            units["Pritschenblock"].astype(str).eq("NICHT VERLADEN")
        ]
        print("BUNDLE",maximum,"loaded parts",loaded_parts,
              "unloaded parts",int(unloaded["Anzahl_Bauteile"].sum()),
              "trips",len(fuhren),"decks",len(platforms))
        self.assertEqual(
            loaded_parts,36,
            "The long 8000mm group and final 3611mm units must not disappear",
        )
        self.assertEqual(len(unloaded),0)
        self.assertGreaterEqual(len(fuhren),1)
        self.assertTrue(app.find_geometry_conflicts(placements,platforms).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(placements,platforms).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(placements).empty)
        for _,deck in platforms.iterrows():
            on_deck=placements[
                placements["Pritsche"].astype(str).eq(str(deck["Pritsche"]))
                & placements["Typ"].isin(["Bund","Bauteil"])
            ]
            self.assertGreater(len(on_deck),0)
            self.assertLessEqual(
                float(on_deck["Gewicht_kg"].sum())
                + float(deck["Eigengewicht_Pritsche_kg"]),
                float(deck["Max_Gewicht_kg"])+.1,
            )
            self.assertLessEqual(
                float((on_deck["Z_mm"]+on_deck["Höhe_mm"]).max()),
                float(deck["Max_Höhe_mm"])+.1,
            )
            self.assertLessEqual(
                float((on_deck["X_mm"]+on_deck["Länge_mm"]).max()),
                (float(deck["Länge_mm"])
                 +float(deck["Überhang_hinten_mm"])
                 +float(deck["Überhang_vorne_mm"]))+.1,
            )
        self.assertTrue(
            (pd.to_numeric(loaded_units.loc[
                loaded_units["Typ"].eq("Bund"),"Gewicht_kg"]
            )<=float(maximum)+.01).all()
        )

    def test_1500_kg_strict_bundle_order(self):
        self.assert_complete_and_safe(bundle_plan(1500.,0.),1500.)

    def test_2500_kg_strict_bundle_order(self):
        self.assert_complete_and_safe(bundle_plan(2500.,0.),2500.)

    def test_existing_optional_bundle_order_flex_is_usable(self):
        result=bundle_plan(1500.,20.)
        self.assert_complete_and_safe(result,1500.)
        # This existing optional control must be routed to a REAL whole
        # bundle candidate only when positive. Original and single-part
        # variant remain untouched.


if __name__=="__main__":
    unittest.main()
