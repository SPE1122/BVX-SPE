"""Replay the 36-part short/mixed reference pattern, without client names.

Hybrid must keep the dynamic bottom geometry, compact the upper level,
preserve all parts and pass the existing safety/retrieval-order checks.
"""
import unittest
from unittest.mock import patch

import pandas as pd
import verladeplanung_entwicklung as app
from loading_hybrid_compact import compact_upper_over_dynamic, _support_ratio


def reference_case():
    sizes = (
        [(1500., 1230.)] * 16
        + [(3611., 1230.)] * 5
        + [(1500., 1025.)] * 3
        + [(8000., 1200.)] * 5
        + [(3611., 1025.)] * 7
    )
    rows = []
    for i, (length, width) in enumerate(sizes, start=1):
        volume = length * width * 180. / 1e9
        rows.append({
            "Index":i, "Stück":1, "Name":"Referenz",
            "Bauteilnummer":f"P{i:02d}", "Pak/Unit":"WP-1",
            "Länge_mm":length, "Breite_mm":width, "Höhe_mm":180.,
            "Volumen_m3":volume, "Gewicht_kg":volume*450.,
        })
    parts = pd.DataFrame(rows)
    options = pd.DataFrame([{
        "Fuhrenoption":"Anhängerzug", "Freigegeben":True,
        "Priorität":1, "Wiederholen_bis_alles_verladen":True,
        "Strategie":"Variante A",
    }])
    platforms = pd.DataFrame([{
        "Fuhrenoption":"Anhängerzug", "Pritschen_Reihenfolge":1,
        "Pritschenname":"Anhänger", "Freigabe":True,
        "Länge_mm":7600., "Breite_mm":2500., "Max_Höhe_mm":2800.,
        "Max_Gewicht_kg":12000., "Eigengewicht_Pritsche_kg":1000.,
        "Überhang_vorne_mm":0., "Überhang_hinten_mm":2000.,
        "Kantholz_erste_Lage_mm":80., "Einlage_zwischen_Lagen_mm":40.,
        "Einlage_allgemein_mm":0., "Drehen_90_erlaubt":False,
        "Runge_aktiv":False, "Rungendicke_mm":120.,
        "Rungenhoehe_mm":2500.,
        "Breite_Bund_auf_schmal_verhindern":True,
        "Mindest_Stützbreite_%":35.,
        "Max_freier_Überhang_Länge_%":0.,
        "Max_freier_Überhang_seitlich_%":0.,
        "Auflager_bei_Verladeplanung_beruecksichtigen":True,
        "Auflager_Strenge":"Nur notwendige Auflager",
    }])
    standards = {
        "Holzdichte":450.,
        "Max_Bundgewicht":2500.,
        "Standard_Kantholz_erste_Lage":80.,
        "Standard_Einlage_zwischen_Lagen":40.,
        "Standard_Einlage_allgemein":0.,
        "Längenversatz_je_Lage":100.,
    }
    return parts, options, platforms, standards


class HybridCompactionTests(unittest.TestCase):
    def test_dynamic_base_compact_top_36_short_mixed_parts(self):
        parts, options, platforms, standards = reference_case()
        # Test the historical one-item hybrid against the original dynamic
        # output. The new main dynamic mode now distributes upper levels
        # itself; without isolation the old helper correctly finds nothing
        # left to improve, making this legacy comparison meaningless.
        with patch(
            "loading_dynamic_upper.distribute_short_parts_on_lower_surfaces",
            side_effect=lambda p, d, u, **kw: (p, pd.DataFrame(), []),
        ):
            base, _, decks, trips, units = app.create_variant_a_loading_plan(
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
            enable_multilayer_compaction=False,
            avoid_unnecessary_overhang=False,
            )
        real = base[base.Typ.eq("Bauteil")].copy()
        self.assertEqual(len(real), 36, "Dynamic reference load must be complete")
        before = float((real.Z_mm+real["Höhe_mm"]).max())
        self.assertLessEqual(before, 2800.)
        improved, summary, report = compact_upper_over_dynamic(
            base, decks, units,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            recompute_summary=app.recompute_summary_from_placements,
        )
        after = float((improved.Z_mm+improved["Höhe_mm"]).max())
        print("HYBRID reference before/after",before,after,report)
        self.assertTrue(report, "Upper short elements were not compacted")
        self.assertLess(after, before - .5)
        self.assertLessEqual(after, 2060.1)
        self.assertEqual(sorted(base.Einheit_ID.astype(str)),
                         sorted(improved.Einheit_ID.astype(str)))
        self.assertEqual(len(trips), 1)
        self.assertEqual(len(decks), 1)
        low = real.loc[real.Z_mm.le(260.1)]
        lower_after = improved.set_index("Einheit_ID")
        for _, row in low.iterrows():
            new = lower_after.loc[row.Einheit_ID]
            self.assertEqual(
                tuple(float(new[field]) for field in ("X_mm","Y_mm","Z_mm")),
                tuple(float(row[field]) for field in ("X_mm","Y_mm","Z_mm")),
            )
        self.assertTrue(app.find_geometry_conflicts(improved,decks).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(improved).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(improved,decks).empty)
        actual = improved.to_dict("records")
        for row in actual:
            others = [r for r in actual if r["Einheit_ID"] != row["Einheit_ID"]]
            self.assertGreaterEqual(
                _support_ratio(others, row, decks.iloc[0], 80.) + .001, .65
            )

    def test_spacer_rendering_has_no_projected_duplicates(self):
        deck = pd.Series({
            "Kantholz_erste_Lage_mm":80.,
            "Einlage_zwischen_Lagen_mm":40.,
            "Einlage_allgemein_mm":0.,
            "Länge_mm":7600., "Breite_mm":2500.,
            "Überhang_hinten_mm":2000.,
        })
        ground = []
        for i, y in enumerate((10., 1260.)):
            ground.append({
                "Typ":"Bauteil", "Einheit_ID":f"E{i}", "X_mm":2000.,
                "Y_mm":y, "Z_mm":80., "Länge_mm":1600.,
                "Breite_mm":1230., "Höhe_mm":180.,
            })
        for i, y in enumerate((10., 1260.)):
            ground.append({
                "Typ":"Bund", "Einheit_ID":f"B{i}", "X_mm":2000.,
                "Y_mm":y, "Z_mm":300., "Länge_mm":1600.,
                "Breite_mm":1230., "Höhe_mm":180.,
            })
        rows = pd.DataFrame(ground)
        side = app._pdf_add_visible_spacer_rows(rows, deck, "side")
        front = app._pdf_add_visible_spacer_rows(rows, deck, "front")
        # Restore the original V118 PDF: one broad 80mm representation
        # across the load, not separate schematic strips per lane.
        self.assertEqual(int(side.Typ.eq("Kantholz").sum()), 1)
        self.assertEqual(int(front.Typ.eq("Kantholz").sum()), 1)
        self.assertEqual(int(side.Typ.eq("Bundeinlage").sum()), 2)
        self.assertEqual(int(front.Typ.eq("Bundeinlage").sum()), 2)
        self.assertEqual(
            str(side.loc[side.Typ.eq("Kantholz"), "Ansicht_Label"].iloc[0]),
            "Kantholz 80",
        )
        self.assertAlmostEqual(
            float(side.loc[side.Typ.eq("Kantholz"),"Höhe_mm"].iloc[0]),80.
        )
        self.assertAlmostEqual(
            float(side.loc[side.Typ.eq("Kantholz"),"Länge_mm"].iloc[0]),7600.
        )
        self.assertAlmostEqual(
            float(front.loc[front.Typ.eq("Kantholz"),"Breite_mm"].iloc[0]),2480.
        )
        # This restores *drawing* behavior; physical support rows remain
        # a separate safety/engineering source of truth.
        actual_support = pd.DataFrame([{
            "Typ":"Unterbau", "Einheit_ID":"UB", "X_mm":2000.,
            "Y_mm":10., "Z_mm":0., "Länge_mm":1600.,
            "Breite_mm":80., "Höhe_mm":80.,
        }])
        visible = app._pdf_add_visible_spacer_rows(
            pd.concat([rows,actual_support],ignore_index=True),deck,"side"
        )
        self.assertEqual(int(visible.Typ.eq("Kantholz").sum()),1)


if __name__ == "__main__":
    unittest.main()
