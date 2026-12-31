"""Actual user's 2026-12-31 36-part diagnostic, git 03af845.

The top contiguous short row (E0003..E0006) begins at x3600, while
the bearing row below begins x2100. Moving the ENTIRE upper row 1500mm
towards the free slot is a valid candidate only if order, bearing, COG,
collisions and every independent planner veto still pass.
"""
import base64
import json
import unittest
import zlib

import pandas as pd
import verladeplanung_entwicklung as planner
from loading_dynamic_surface_fill import (
    _arrangement_score,slide_contiguous_upper_short_rows
)
from loading_hybrid_compact import _support_ratio
from loading_shelf_search import _respects_order

DATA="eNqd1VGuhCAMBdC9zDchbYECC3irmMz+t/EuMqKQTKx+6RiPYHvrvN+vP6KgLxfUCRF5cszikyvtNChzu0KS2mG7JrX68nEdJsA0YFC7jJDRpdxvu7FkAAwD3llSIGVeUtQkGZKXNY2UQGkurU1KfeG3Y93kdlOM7bR8nyX9sMGcs9cdFsAyQRUTzIB5goVMEPkRnWAtJoj8SJogs5okWiI86tpLOhdWwkFDqj4Pi54ILbbX9tIyusJ1sb281xaN4bLYXuFri95wXmwttvdF8EVcLiJHfPv7curPO4eQJfoUd4txk+A0PLGYcYmu8Km7wUYZiWJ1kb+vpnREY8fn9+VYfRwYqeI2Zo8wNs3Rqf7c9G+KWjE+TfyAokUsaOUDiklgTMKTVTEITCMY5zBfWsIg1JGLexRzUNbeGrdMmIN8tDbfsgiVznFMxh0jUWnOhFUiTnGOhFW2vi696R+La9oG/uhNvkPb3+ucw8v9fv4BoyCd8g=="


def actual_plan():
    raw=json.loads(zlib.decompress(base64.b64decode(DATA)).decode("utf-8"))
    rows=[dict(
        Einheit_ID=str(uid),Bauteile=str(uid),Typ="Bauteil",
        Logische_Reihenfolge_im_Block=int(rank),
        X_mm=float(x),Y_mm=float(y),Z_mm=float(z),
        Länge_mm=float(length),Breite_mm=float(width),
        Höhe_mm=float(height),Gewicht_kg=float(weight),
        Pritsche="F01 Anhänger",Fuhre_Nr=1,
        Fuhrenoption="Anhängerzug",Pritschenname="Anhänger",
    ) for uid,rank,x,y,z,length,width,height,weight in raw]
    deck=pd.Series({
        "Pritsche":"F01 Anhänger","Fuhre_Nr":1,
        "Fuhrenoption":"Anhängerzug","Pritschenname":"Anhänger",
        "Länge_mm":7600.,"Breite_mm":2500.,"Max_Höhe_mm":2800.,
        "Max_Gewicht_kg":12000.,"Eigengewicht_Pritsche_kg":1000.,
        "Überhang_hinten_mm":2000.,"Überhang_vorne_mm":0.,
        "Kantholz_erste_Lage_mm":80.,"Einlage_zwischen_Lagen_mm":40.,
        "Einlage_allgemein_mm":0.,"Mindest_Stützbreite_%":35.,
        "Max_freier_Überhang_Länge_%":0.,
        "Max_freier_Überhang_seitlich_%":0.,
        "Auflager_bei_Verladeplanung_beruecksichtigen":True,
        "Auflager_Strenge":"Nur notwendige Auflager","Runge_aktiv":False,
    })
    ranks={r["Einheit_ID"]:-r["Logische_Reihenfolge_im_Block"] for r in rows}
    return rows,deck,ranks


class UpperRowSlidingRegression(unittest.TestCase):
    def test_actual_36_shifts_top_contiguous_row_into_empty_1500_slot(self):
        rows,deck,ranks=actual_plan()
        assert len(rows)==36
        before={r["Einheit_ID"]:r for r in rows}
        result,count=slide_contiguous_upper_short_rows(
            rows,deck,ranks,
            geometry=planner.find_geometry_conflicts,
            support_chain=planner._pinned_manual_support_chain_issues,
            physical=planner._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        after={r["Einheit_ID"]:r for r in result}
        print("ACTUAL 36 TOP ROW SHIFT",count,[
            (uid,before[uid]["X_mm"],after[uid]["X_mm"])
            for uid in ("E0003","E0004","E0005","E0006")
        ])
        self.assertEqual(len(result),36)
        self.assertGreaterEqual(count,4)
        for uid in ("E0003","E0004","E0005","E0006"):
            self.assertAlmostEqual(
                after[uid]["X_mm"],before[uid]["X_mm"]-1500.
            )
            self.assertEqual(after[uid]["Y_mm"],before[uid]["Y_mm"])
            self.assertEqual(after[uid]["Z_mm"],before[uid]["Z_mm"])
        self.assertEqual(sorted(before),sorted(after))
        for old in rows:
            if old["Länge_mm"]>2550. or old["Z_mm"]<=260.1:
                new=after[old["Einheit_ID"]]
                self.assertEqual(
                    (old["X_mm"],old["Y_mm"],old["Z_mm"]),
                    (new["X_mm"],new["Y_mm"],new["Z_mm"]),
                )
        self.assertLess(
            _arrangement_score(result,2550.,deck),
            _arrangement_score(rows,2550.,deck),
        )
        self.assertLessEqual(
            max(r["Z_mm"]+r["Höhe_mm"] for r in result),1700.
        )
        final=pd.DataFrame(result)
        platform=pd.DataFrame([deck])
        self.assertTrue(_respects_order(final,ranks))
        self.assertTrue(planner.find_geometry_conflicts(final,platform).empty)
        self.assertTrue(planner._pinned_manual_support_chain_issues(final,platform).empty)
        self.assertTrue(planner._pinned_manual_physical_conflicts(final).empty)
        min_bearing=min(_support_ratio(rows,r,deck,80.) for r in rows)
        self.assertGreaterEqual(
            min(_support_ratio(result,r,deck,80.) for r in result)+1e-6,
            max(.65,min_bearing),
        )


if __name__ == "__main__":
    unittest.main()
