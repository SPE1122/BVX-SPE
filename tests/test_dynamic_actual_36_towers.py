"""Anonymized real Dec-30 36-part positions: test physical short towers.

This fixture reproduces the relative geometry supplied by the user. It must
show fewer short-on-short contacts after the *group* repack, unlike merely
hiding individual tallest rows in the rendered PDF.
"""
import base64
import json
import zlib
import unittest
import pandas as pd
import verladeplanung_entwicklung as app
from loading_dynamic_upper import (
    _rebuild_upper_layer, _short_on_short_links,
)
from loading_hybrid_compact import _support_ratio

_PAYLOAD="eNqdljFuwzAMRe+SOXBFUpLltUBOEWQI2g4FOjb3LynFjWN9wHQmGw/yiyjyOz6fD6cQJB+Oh/fr7ffr+0fvTp+3j+ubQclDOFIKwS7EQzoWu5VMZCRwsktjIgPR5diECQkVSloIJe8wRmRUKFGXJm6P79miIKFCXfQQ7toiI6NC4fUWOfuMhIwKhbo9epUBKRVKWLfaaeQJGA3yVFXVWB+O0W5LaL/B7VKFJWsXZ19BPoVcVr7MLt+IfAp5XPlKcPlQWAxyXvmm4vKhrBhsB77wEWWXEEXFIMd6aDlrc+9T01oyt33ZY5IySJmVKCwGWTpl68q2EqXFIHOnbI3ZVqK4GGRaPN7G+nm4WR5HKdM0jHFWorgYfCqyydpZbioJ5cUgTZ2yneW2EkXGIJVO2c5yW4lSY5DGTjkVnxIFxyDlRceXyv+fWShJl4U0K1F2DFLqlPf0bDtRfAxSrEFM6QUnyo9BsvxESW2w60BHnxHFxyBxX7nXifJjsDZ2VbnXiQJksFb7VHlilzGg/Cib+rq9RhQfZaWv2mtE6VE2rmseg8+HoqOsD47biJKjLPU1e41werTRunDM7a2zZ3IC/IPQN6/VTC/44AeffvhYxSXt96H3hLJYHXt8lz9HrIfG"
_COLUMNS=("Einheit_ID","Typ","Bauteile","Logische_Reihenfolge_im_Block",
          "X_mm","Y_mm","Z_mm","Länge_mm","Breite_mm","Höhe_mm","Gewicht_kg")


class Real36TowerTests(unittest.TestCase):
    def test_reconstruct_all_upper_short_elements_as_flatter_layer(self):
        source=json.loads(zlib.decompress(base64.b64decode(_PAYLOAD)).decode("utf-8"))
        rows=[dict(zip(_COLUMNS,rec),Pritsche="F01 LKW") for rec in source]
        # Only numeric coordinates are significant for the test; no names
        # or associated customer data need to be preserved.
        for item in rows:
            item["Bauteile"] = str(item["Einheit_ID"])
        deck=pd.Series({
            "Pritsche":"F01 LKW", "Länge_mm":7600., "Breite_mm":2500.,
            "Max_Höhe_mm":2800., "Max_Gewicht_kg":15000.,
            "Überhang_hinten_mm":1500., "Überhang_vorne_mm":0.,
            "Kantholz_erste_Lage_mm":80., "Einlage_allgemein_mm":0.,
            "Einlage_zwischen_Lagen_mm":40.,
            "Mindest_Stützbreite_%":35.,
            "Auflager_bei_Verladeplanung_beruecksichtigen":True,
        })
        ranks={
            str(r["Einheit_ID"]):-int(r["Logische_Reihenfolge_im_Block"])
            for r in rows
        }
        self.assertEqual(len(rows),36)
        before=max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in rows)
        links_before=_short_on_short_links(rows,2550.)
        self.assertGreaterEqual(links_before,5)
        improved,moves=_rebuild_upper_layer(
            rows,deck,ranks,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        after=max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in improved)
        links_after=_short_on_short_links(improved,2550.)
        print("REAL 36 upper group: before height",before,
              "after",after,"short tower links",links_before,
              links_after,"moved",moves)
        self.assertGreaterEqual(moves,3)
        self.assertLess(links_after,links_before)
        self.assertLessEqual(after,before+.1)
        self.assertEqual(
            sorted(str(r["Einheit_ID"]) for r in rows),
            sorted(str(r["Einheit_ID"]) for r in improved)
        )
        by_id={str(r["Einheit_ID"]):r for r in improved}
        for orig in rows:
            if float(orig["Länge_mm"])>=3000. or float(orig["Z_mm"])<=440.1:
                now=by_id[str(orig["Einheit_ID"])]
                self.assertEqual(
                    tuple(float(now[key]) for key in ("X_mm","Y_mm","Z_mm")),
                    tuple(float(orig[key]) for key in ("X_mm","Y_mm","Z_mm"))
                )
        df=pd.DataFrame(improved)
        platform_frame=pd.DataFrame([deck])
        self.assertTrue(app.find_geometry_conflicts(df,platform_frame).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(df,platform_frame).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(df).empty)
        min_before=min(_support_ratio(rows,r,deck,80.) for r in rows)
        min_after=min(_support_ratio(improved,r,deck,80.) for r in improved)
        self.assertGreaterEqual(min_after+.0001,min_before)


if __name__=="__main__":
    unittest.main()
