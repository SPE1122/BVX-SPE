"""3D preview physical coordinates and front/rear overhang regression."""
import unittest
import pandas as pd

from loading_3d_viewer import overhang_dimensions, make_loading_3d_figure


class Loading3DCoordinatesTests(unittest.TestCase):
    def _deck(self):
        return pd.Series({
            "Pritsche":"F01 LKW", "Länge_mm":7600.,
            "Breite_mm":2500., "Überhang_hinten_mm":1500.,
            "Überhang_vorne_mm":0.,
        })

    def test_rear_load_extends_400_mm_past_real_physical_deck(self):
        rows = pd.DataFrame([
            {"Pritsche":"F01 LKW","Typ":"Bauteil","Einheit_ID":"E1",
             "Ansicht_Label":"Test/1","X_mm":1100., "Y_mm":25.,
             "Z_mm":80., "Länge_mm":8000.,
             "Breite_mm":1200., "Höhe_mm":180.},
        ])
        metrics = overhang_dimensions(rows,self._deck())
        self.assertEqual(metrics["rear_overhang_mm"],400.)
        self.assertEqual(metrics["front_overhang_mm"],0.)
        self.assertEqual(metrics["load_start_from_rear_mm"],-400.)
        self.assertEqual(metrics["load_end_from_rear_mm"],7600.)
        self.assertEqual(metrics["rear_allowed_mm"],1500.)
        fig=make_loading_3d_figure(rows,self._deck())
        self.assertIn("Überhang hinten 400 mm",fig.layout.title.text)
        self.assertIn("X von hinten",fig.layout.scene.xaxis.title.text)
        self.assertTrue(any(
            getattr(t,"hovertemplate","") is not None
            and "Test/1" in str(getattr(t,"hovertemplate",""))
            and "-400 bis 7600" in str(getattr(t,"hovertemplate",""))
            for t in fig.data
        ))
        self.assertIn("VORNE",str(fig.to_dict()))

    def test_front_rear_limits_and_real_overhang_distinct(self):
        deck=self._deck()
        deck["Überhang_vorne_mm"]=400.
        rows=pd.DataFrame([
            {"Pritsche":"F01 LKW","Typ":"Bauteil","Einheit_ID":"E2",
             "Ansicht_Label":"Test/2","X_mm":1600., "Y_mm":15.,
             "Z_mm":80., "Länge_mm":7900.,
             "Breite_mm":1200., "Höhe_mm":180.},
        ])
        actual=overhang_dimensions(rows,deck)
        self.assertEqual(actual["front_overhang_mm"],400.)
        self.assertEqual(actual["rear_overhang_mm"],0.)
        self.assertEqual(actual["rear_allowed_mm"],1500.)
        self.assertEqual(actual["front_allowed_mm"],400.)


if __name__=="__main__":
    unittest.main()
