"""Actual Dec-31 user's 36-part upload: left top row has free space.

Regression must move the top short part from the right-hand narrow tower
onto a real spare bearing area at the SAME Z on the left, without raising
load height, losing any element, changing the long base, or breaking
retrieval order / collision / bearing / longitudinal overhang checks.
"""
import base64
import json
import unittest
import zlib

import pandas as pd
import verladeplanung_entwicklung as planner
from loading_dynamic_upper import (
    _fill_free_top_surfaces_across_lanes, _max_short_tower_depth,
    _short_tower_depths,
)
from loading_hybrid_compact import _support_ratio, _cog_deviation
from loading_shelf_search import _respects_order

_DATA = "eNqdlktuwzAMRO+SteCKpL4HyCmCLIr2Cr1/SSvRWAYCy175wUgeJM1QyeNxu3sv6eZu99+/n+8vQ0mOvfeLd0S8RFcMJRHZG8/RHus7rnUpT9ccEQ5Fid0haV4SIFGU4GJu3zixEIFDUaQ7ziyEIVEUHhfCaUpCkCgK7VYyafGwKIofw5mTcO0SQ66O0ipZPx+CYXlpuT1WR855SW9HgUORy+BIPOXIcChyHhzFTznQVkNOg6OWKQfaashxcBClKQnyNWTqybRQxmhYYJFYl9w1CNiQ/U7T0jnUECI2pLrTtICONUjZkMpO0zI61iBoQ8o7TS1zZ4M5NGR2uTBjhNrZUGzqbfuJwxLDW4M7wZDFJbmiwfVkyMEV2rRG5iyE/hpScoFex5A82vf2bM+GQl1C96DDhmR3wSUPdmVIwaX0cVefLThiQ9Jrly5YkLchsVbkggWDaUg6mFfWgrk0JN+7tx2oQ43HXCrV3rxzEkylUtk3ZnJHHkOplNGXfMqC/iqlcQbi5H7QXaU4Nm7Wgd4qhbFvs45NUzTiXcLtrjuWbC4pvRWQcD4j2fxt0V95JNyyOdzP8x/sMgUl"


def upload_geometry():
    records=json.loads(zlib.decompress(base64.b64decode(_DATA)).decode())
    rows=[]
    for item in records:
        uid, name, rank, x, y, z, length, width, height, weight = item
        rows.append(dict(
            Einheit_ID=str(uid),Bauteile=str(name),Typ="Bauteil",
            Logische_Reihenfolge_im_Block=int(rank),
            X_mm=float(x),Y_mm=float(y),Z_mm=float(z),
            Länge_mm=float(length),Breite_mm=float(width),
            Höhe_mm=float(height),Gewicht_kg=float(weight),
            Pritsche="F01 Anhänger",Fuhre_Nr=1,
            Fuhrenoption="Anhängerzug",Pritschenname="Anhänger",
        ))
    deck=pd.Series({
        "Pritsche":"F01 Anhänger", "Fuhre_Nr":1,
        "Fuhrenoption":"Anhängerzug", "Pritschenname":"Anhänger",
        "Länge_mm":7600., "Breite_mm":2500.,
        "Max_Höhe_mm":2800., "Max_Gewicht_kg":12000.,
        "Eigengewicht_Pritsche_kg":1000.,
        "Überhang_hinten_mm":2000., "Überhang_vorne_mm":0.,
        "Kantholz_erste_Lage_mm":80., "Einlage_zwischen_Lagen_mm":40.,
        "Einlage_allgemein_mm":0.,
        "Mindest_Stützbreite_%":35.,
        "Max_freier_Überhang_Länge_%":0.,
        "Max_freier_Überhang_seitlich_%":0.,
        "Auflager_bei_Verladeplanung_beruecksichtigen":True,
        "Auflager_Strenge":"Nur notwendige Auflager",
        "Runge_aktiv":False,
    })
    return rows,deck


class Current36LateralFillTests(unittest.TestCase):
    def test_free_left_upper_slots_used_without_disrupting_order(self):
        rows,deck=upload_geometry()
        self.assertEqual(len(rows),36)
        before={r["Einheit_ID"]:r for r in rows}
        self.assertEqual(before["E0003"]["Y_mm"],1270.)
        self.assertEqual(before["E0003"]["Z_mm"],1520.)
        ranks={
            r["Einheit_ID"]:-r["Logische_Reihenfolge_im_Block"]
            for r in rows
        }
        part=before["E0003"]
        testpart=dict(part,X_mm=2100.,Y_mm=25.)
        trial=[r for r in rows if r["Einheit_ID"]!="E0003"]+[testpart]
        tdf=pd.DataFrame(trial)
        baseline_cog=_cog_deviation(rows,deck)
        new_cog=_cog_deviation(trial,deck)
        print("DEBUG LEFT E3 candidate",
            "full_ratio", min(_support_ratio(trial,r,deck,80.) for r in trial),
            "baseline_ratio", min(_support_ratio(rows,r,deck,80.) for r in rows),
            "order", _respects_order(tdf,ranks),
            "geometry",len(planner.find_geometry_conflicts(tdf,pd.DataFrame([deck]))),
            "support",len(planner._pinned_manual_support_chain_issues(tdf,pd.DataFrame([deck]))),
            "physical",len(planner._pinned_manual_physical_conflicts(tdf)),
            "cog",baseline_cog,new_cog,
            "tower",_max_short_tower_depth(trial,2550.))
        result,count=_fill_free_top_surfaces_across_lanes(
            rows,deck,ranks,
            geometry=planner.find_geometry_conflicts,
            support_chain=planner._pinned_manual_support_chain_issues,
            physical=planner._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        after={r["Einheit_ID"]:r for r in result}
        depth_before=_max_short_tower_depth(rows,2550.)
        depth_after=_max_short_tower_depth(result,2550.)
        top_left_before=sum(
            r["Z_mm"]==1520. and r["Y_mm"]<100.
            for r in rows if r["Länge_mm"]<=1500.1
        )
        top_left_after=sum(
            r["Z_mm"]==1520. and r["Y_mm"]<100.
            for r in result if r["Länge_mm"]<=1500.1
        )
        print("CURRENT DEC31 LEFT TOP",top_left_before,"->",top_left_after,
              "TOWER DEPTH",depth_before,"->",depth_after,
              "LATERAL MOVES",count)
        self.assertGreater(count,0)
        self.assertGreater(top_left_after,top_left_before)
        self.assertLessEqual(depth_after,depth_before)
        self.assertLess(
            sum(d>=3 for d in _short_tower_depths(result,2550.).values()),
            sum(d>=3 for d in _short_tower_depths(rows,2550.).values()),
            "Must remove one visibly tall short-item column",
        )
        self.assertLess(after["E0003"]["Y_mm"],100.)
        self.assertAlmostEqual(after["E0003"]["Z_mm"],1520.)
        self.assertEqual(sorted(before),sorted(after))
        self.assertLessEqual(
            max(r["Z_mm"]+r["Höhe_mm"] for r in result),1700.
        )
        for uid,item in before.items():
            if item["Länge_mm"]>2550. or item["Z_mm"]<=260.1:
                other=after[uid]
                self.assertEqual(
                    (item["X_mm"],item["Y_mm"],item["Z_mm"]),
                    (other["X_mm"],other["Y_mm"],other["Z_mm"]),
                )
        df=pd.DataFrame(result);deck_df=pd.DataFrame([deck])
        self.assertTrue(planner.find_geometry_conflicts(df,deck_df).empty)
        self.assertTrue(planner._pinned_manual_support_chain_issues(df,deck_df).empty)
        self.assertTrue(planner._pinned_manual_physical_conflicts(df).empty)
        before_min=min(_support_ratio(rows,r,deck,80.) for r in rows)
        after_min=min(_support_ratio(result,r,deck,80.) for r in result)
        self.assertGreaterEqual(after_min+.0001,before_min)


if __name__=="__main__":
    unittest.main()
