"""Regression from user's latest 36-element ZIP (git f22783a).

A short top roof may gain 720mm in Z by sitting on an available short
bearer, even when it creates a THIRD short-on-short layer. The previous
lexicographic ('tall count' before weighted Z) scorer rejected this.
All official order/support/physical validators must pass; never force
a placement just because its 3D rectangle appears visually free.
"""
import base64
import json
import unittest
import zlib

import pandas as pd
import verladeplanung_entwicklung as app
from loading_dynamic_surface_fill import (
    lower_short_roof_parts_on_real_bearing, _cog_bounded,
)
from loading_dynamic_upper import (
    _short_tower_depths, _max_short_tower_depth,
    distribute_short_parts_on_lower_surfaces,
)
from loading_hybrid_compact import _support_ratio, _cog_deviation
from loading_shelf_search import _respects_order

_DATA="eNqd1VGygyAMBdC99JthkgABFvBW0en+t9GLWCrM9Bn90joeweTGPp+PP6KgDxfUCRF5cszikyvtNChzu0KS2mG7JrX68nIdJsA0YFC7jJDRpdxvu7BkAAwDXllSIGVeUtQkGZKXNY2UQGkurU1KfeC3Y93kdlOM7bTsz5J+2GDO2esHFsAyQRUTzIB5goVMEPkRnWAtJoj8SJogs5okWiI86tpLOhdWwpeGVH0eFj0RWmyv7alldIXrYnt5zy0aw2WxvcLnFr3hvNhabO+L4AuCr8f49vfl1J93DCFL9Cl+LMZNgkPyb1jMuERX+NDdYKOMRLG6uC/bX3ePxgcf35dj9XFgpIrbmN3C2DRHp/pz078pasX4NPENihaxoJU3KCaBMQl3VsUgMI1gHMN8agmDUEcurlHMQVl7a9wyYQ7yt7X5kkWodI5jMu4YiUpzJqwScYpzJKyy/dHNibDKNu9zIKyyZWnJQ/9A/UNfb8LznZ0="


def last_user_case():
    raw=json.loads(zlib.decompress(base64.b64decode(_DATA)).decode())
    rows=[]
    for uid,rank,x,y,z,ln,wd,ht,wt in raw:
        rows.append(dict(
            Einheit_ID=str(uid), Bauteile=str(uid),Typ="Bauteil",
            Pritsche="F01 Anhänger", Fuhre_Nr=1,
            Fuhrenoption="Anhängerzug", Pritschenname="Anhänger",
            Logische_Reihenfolge_im_Block=int(rank),
            X_mm=float(x),Y_mm=float(y),Z_mm=float(z),
            Länge_mm=float(ln),Breite_mm=float(wd),
            Höhe_mm=float(ht),Gewicht_kg=float(wt),
        ))
    deck=pd.Series({
        "Pritsche":"F01 Anhänger", "Fuhre_Nr":1,
        "Fuhrenoption":"Anhängerzug","Pritschenname":"Anhänger",
        "Länge_mm":7600.,"Breite_mm":2500.,
        "Max_Höhe_mm":2800.,"Max_Gewicht_kg":12000.,
        "Eigengewicht_Pritsche_kg":1000.,
        "Überhang_hinten_mm":2000.,"Überhang_vorne_mm":0.,
        "Kantholz_erste_Lage_mm":80.,"Einlage_zwischen_Lagen_mm":40.,
        "Einlage_allgemein_mm":0.,
        "Mindest_Stützbreite_%":35.,
        "Max_freier_Überhang_Länge_%":0.,
        "Max_freier_Überhang_seitlich_%":0.,
        "Auflager_bei_Verladeplanung_beruecksichtigen":True,
        "Auflager_Strenge":"Nur notwendige Auflager",
        "Runge_aktiv":False,
    })
    ranks={r["Einheit_ID"]:-r["Logische_Reihenfolge_im_Block"] for r in rows}
    return rows,deck,ranks


class LowerTopShortRoofTests(unittest.TestCase):
    def check_valid(self, original, result, deck, ranks):
        self.assertEqual(len(result),36)
        self.assertEqual(
            sorted(r["Einheit_ID"] for r in original),
            sorted(r["Einheit_ID"] for r in result),
        )
        df=pd.DataFrame(result)
        p=pd.DataFrame([deck])
        self.assertTrue(_respects_order(df,ranks))
        self.assertTrue(app.find_geometry_conflicts(df,p).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(df,p).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(df).empty)
        baseline_floor=min(
            _support_ratio(original,r,deck,80.) for r in original
        )
        self.assertGreaterEqual(
            min(_support_ratio(result,r,deck,80.) for r in result)+1e-6,
            max(.65,baseline_floor),
        )
        self.assertLessEqual(
            max(r["Z_mm"]+r["Höhe_mm"] for r in result),
            max(r["Z_mm"]+r["Höhe_mm"] for r in original)+.1,
        )
        self.assertTrue(_cog_bounded(
            result,_cog_deviation(original,deck),deck
        ))
        lookup={r["Einheit_ID"]:r for r in result}
        for old in original:
            if old["Länge_mm"]>2550. or old["Z_mm"]<=260.1:
                new=lookup[old["Einheit_ID"]]
                self.assertEqual(
                    tuple(old[k] for k in ("X_mm","Y_mm","Z_mm")),
                    tuple(new[k] for k in ("X_mm","Y_mm","Z_mm")),
                )

    def test_user_ed2_new_lower_position_real_full_safety(self):
        rows,deck,ranks=last_user_case()
        before={r["Einheit_ID"]:r for r in rows}
        self.assertEqual(len(rows),36)
        self.assertEqual(before["E0002"]["Z_mm"],1520.)
        alternative=[
            dict(r,X_mm=7111.,Y_mm=1260.,Z_mm=800.)
            if r["Einheit_ID"]=="E0002" else dict(r)
            for r in rows
        ]
        self.assertAlmostEqual(
            _support_ratio(
                [r for r in alternative if r["Einheit_ID"]!="E0002"],
                alternative[[r["Einheit_ID"] for r in alternative].index("E0002")],
                deck,80.
            ),1.,places=3,
        )
        self.check_valid(rows,alternative,deck,ranks)

    def test_optimizer_prefers_deeper_bearing_over_one_extra_short_contact(self):
        rows,deck,ranks=last_user_case()
        result,moved=lower_short_roof_parts_on_real_bearing(
            rows,deck,ranks,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        before={r["Einheit_ID"]:r for r in rows}
        after={r["Einheit_ID"]:r for r in result}
        old_weighted=sum(r["Z_mm"]*r["Gewicht_kg"] for r in rows)
        new_weighted=sum(r["Z_mm"]*r["Gewicht_kg"] for r in result)
        print("REAL 36 short roof lowered",moved,
              "weighted_z",round(old_weighted,2),round(new_weighted,2),
              "E2 xyz",tuple(after["E0002"][k] for k in ("X_mm","Y_mm","Z_mm")),
              "max_short_depth",_max_short_tower_depth(result,2550.))
        self.assertGreater(moved,0)
        self.assertLess(new_weighted,old_weighted-50000.)
        self.assertLessEqual(_max_short_tower_depth(result,2550.),3)
        self.check_valid(rows,result,deck,ranks)

    def test_existing_36_plan_keeps_safe_full_postprocess(self):
        rows,deck,ranks=last_user_case()
        initial=pd.DataFrame(rows)
        used=pd.DataFrame([deck])
        units=pd.DataFrame([
            {"Einheit_ID":r["Einheit_ID"],
             "Pritschenblock":"F01 Anhänger",
             "Logische_Reihenfolge_im_Block":
                r["Logische_Reihenfolge_im_Block"]}
            for r in rows
        ])
        out,summary,report=distribute_short_parts_on_lower_surfaces(
            initial,used,units,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            recompute_summary=app.recompute_summary_from_placements,
            min_support_ratio=.65,
        )
        self.assertTrue(report)
        print("FULL POSTPROCESS lower roof report",report)
        self.assertGreater(
            sum(
                int(x.get("Gezielt tiefer platzierte kurze Elemente",0))
                + int(x.get("Lagenweise neu verteilte kurze Elemente",0))
                for x in report
            ),0,
        )
        self.check_valid(rows,out.to_dict("records"),deck,ranks)


if __name__=="__main__":
    unittest.main()
