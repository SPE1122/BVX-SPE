"""Display-only 3D regression tests: members, rotation, fallbacks and grouping."""
import unittest

import pandas as pd
from loading_3d_viewer import make_loading_3d_figure, _part_rows_for_view


def bundle(rotation=0):
    return pd.Series({
        "Pritsche": "F01", "Typ": "Bund", "Einheit_ID": "B0001",
        "Anzahl_Bauteile": 2, "Bauteile_Liste": "A|B",
        "Ansicht_Liste": "PB1|PB1", "Ansicht_Label": "PB1",
        "Einzellängen_mm": "1500|3000", "Einzelbreiten_mm": "1000|1200",
        "Einzelhöhen_mm": "180|200",
        "Einlage_allgemein_mm": 20., "Bundeinlage_mm": 40.,
        "Länge_mm": 3000., "Breite_mm": 400. if rotation == 90 else 1200.,
        "Höhe_mm": 1200. if rotation == 90 else 400.,
        "X_mm": 500., "Y_mm": 100., "Z_mm": 80.,
        "Drehung": rotation, "Gewicht_kg": 300.,
    })


class ViewerTest(unittest.TestCase):
    def test_actual_member_dimensions_and_order(self):
        row = bundle()
        before = row.copy()
        members, expanded = _part_rows_for_view(row)
        self.assertTrue(expanded)
        self.assertEqual([v["Bauteile_Liste"] for v in members], ["B", "A"])
        self.assertEqual([v["Z_mm"] for v in members], [80., 300.])
        self.assertEqual([v["Länge_mm"] for v in members], [3000., 1500.])
        self.assertEqual([v["Breite_mm"] for v in members], [1200., 1000.])
        self.assertEqual([v["Höhe_mm"] for v in members], [200., 180.])
        pd.testing.assert_series_equal(row, before)

    def test_smaller_bottom_is_centered(self):
        row = bundle()
        row["Einzellängen_mm"] = "3000|1500"
        row["Einzelbreiten_mm"] = "1200|1000"
        copy = row.copy()
        members, expanded = _part_rows_for_view(row)
        self.assertTrue(expanded)
        self.assertEqual(members[0]["X_mm"], 1250.)
        self.assertEqual(members[0]["Y_mm"], 200.)
        self.assertEqual(members[1]["X_mm"], 500.)
        self.assertEqual(members[1]["Y_mm"], 100.)
        pd.testing.assert_series_equal(row,copy)

    def test_rotated_bundle(self):
        members, expanded = _part_rows_for_view(bundle(90))
        self.assertTrue(expanded)
        self.assertEqual([v["Y_mm"] for v in members], [100., 320.])
        self.assertEqual([v["Z_mm"] for v in members], [80., 80.])
        self.assertEqual([v["Breite_mm"] for v in members], [200., 180.])
        self.assertEqual([v["Höhe_mm"] for v in members], [1200., 1000.])

    def test_inconsistent_geometry_preserves_envelope(self):
        row = bundle()
        row["Einzelhöhen_mm"] = "180|190"
        members, expanded = _part_rows_for_view(row)
        self.assertFalse(expanded)
        pd.testing.assert_series_equal(members[0], row)

    def test_plotly_groups_and_hover(self):
        rows = pd.DataFrame([bundle()])
        before = rows.copy(deep=True)
        fig = make_loading_3d_figure(rows, {
            "Pritsche": "F01", "Länge_mm": 7600., "Breite_mm": 2500.,
            "Überhang_hinten_mm": 1500., "Überhang_vorne_mm": 0.,
        })
        mesh = [t for t in fig.data if t.type == "mesh3d"
                and t.legendgroup == "bundle:B0001"]
        self.assertEqual(len(mesh), 2)
        self.assertEqual(sum(bool(t.showlegend) for t in mesh), 1)
        self.assertIn("<b>B</b>", mesh[0].hovertemplate)
        self.assertIn("Bund B0001", mesh[0].hovertemplate)
        self.assertIn("<b>A</b>", mesh[1].hovertemplate)
        self.assertEqual(min(mesh[0].x), -1000.)
        self.assertEqual(max(mesh[0].x), 2000.)
        self.assertEqual(max(mesh[1].x), 500.)
        self.assertEqual(len([t for t in fig.data
                              if t.legendgroup == "bundle:B0001"]), 6)
        labels=[t for t in fig.data if t.type=="scatter3d" and t.mode=="text" and t.legendgroup=="bundle:B0001"]
        self.assertEqual(len(labels),2)
        self.assertTrue(all(t.text[0]=="B1:PB1" for t in labels))
        pd.testing.assert_frame_equal(rows, before)
        self.assertIn("Plotly.newPlot", fig.to_html(include_plotlyjs=True))


if __name__ == "__main__":
    unittest.main()
