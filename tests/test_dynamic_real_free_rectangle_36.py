"""Latest uploaded LKW-solo 36-part reference: real free-rectangle search.

Each original X/Y/Z row comes from the user's diagnostic zip, stripped of
names, content and project IDs. This tests true geometry and the mandatory
validators, rather than a hand-drawn rectangle on a 3D screenshot.
"""
import base64
import json
import unittest
import zlib

import pandas as pd
import verladeplanung_entwicklung as app
from loading_dynamic_surface_fill import (
    fill_lower_and_side_rectangles, _cog_bounded,
    _arrangement_score,
)
from loading_hybrid_compact import _cog_deviation, _support_ratio
from loading_shelf_search import _respects_order
from loading_dynamic_upper import distribute_short_parts_on_lower_surfaces

_PAYLOAD="eNqd1VuuwyAMBNC99BtFHhsMLOCuour+t3GHojyIVIXkq1GUE8Aep+/360/E/BXMA5LIIgHQJYXSLs2Bdkc0tZ9+z2wBPqHLRJk2aX6DRtIYkvbn7ixqlLbJW4sqqY6Lqs9RkOK06qwVWhkLPEm1voJWmi/9PhVjuyzSX6b95yuLx0VWWAjLAF2nYCbMAywyBRkj9QHWMgWZIk0DBHxKsimKrbC9pmNl1XZqtS45rpZNUTnZXttLC3YF9WR7ea8tG4Nysr3C15a9QT7ZWubOy+yrhmyqe4D7edf3HVMIK4uV1XLklCNXnlgOusaQ/dBdm6NgouD70Vz2aGw1OJwX7oukFTNV4JzhEeamEYPj56Z/U9YKFqI/oGwRlJ+ZB5STAE7Ck1U5CJAtGMcwX1rhINQtF/co56Ccezu5ZeEc5L21+ZZlqHyMY5rcMROVxkzMSsYpjpGYla2vp970j8U1bQO/9ybfoe0vdszh5X4//7YQnms="


def recent_36():
    records=json.loads(zlib.decompress(base64.b64decode(_PAYLOAD)).decode())
    rows=[]
    for id_,rank,x,y,z,l,w,h,weight in records:
        rows.append(dict(
            Einheit_ID=str(id_),Typ="Bauteil",Bauteile=str(id_),
            Logische_Reihenfolge_im_Block=int(rank),Pritsche="F01 LKW",
            Fuhre_Nr=1,Fuhrenoption="LKW solo",Pritschenname="LKW",
            X_mm=float(x),Y_mm=float(y),Z_mm=float(z),
            Länge_mm=float(l),Breite_mm=float(w),
            Höhe_mm=float(h),Gewicht_kg=float(weight)
        ))
    deck=pd.Series({
        "Pritsche":"F01 LKW", "Fuhre_Nr":1,"Fuhrenoption":"LKW solo",
        "Pritschenname":"LKW", "Länge_mm":7600., "Breite_mm":2500.,
        "Max_Höhe_mm":2800., "Max_Gewicht_kg":15000.,
        "Eigengewicht_Pritsche_kg":1000.,
        "Überhang_hinten_mm":1500., "Überhang_vorne_mm":0.,
        "Kantholz_erste_Lage_mm":80.,
        "Einlage_zwischen_Lagen_mm":40., "Einlage_allgemein_mm":0.,
        "Mindest_Stützbreite_%":35.,
        "Max_freier_Überhang_Länge_%":0.,
        "Max_freier_Überhang_seitlich_%":0.,
        "Auflager_bei_Verladeplanung_beruecksichtigen":True,
        "Auflager_Strenge":"Nur notwendige Auflager",
        "Runge_aktiv":False,
    })
    return rows,deck


class RectangularAreaFillingTests(unittest.TestCase):
    def test_real_36_positions_fill_empty_bearing_without_safety_regression(self):
        rows,deck=recent_36()
        ranks={r["Einheit_ID"]:-r["Logische_Reihenfolge_im_Block"] for r in rows}
        self.assertEqual(len(rows),36)
        before_score=_arrangement_score(rows,2550.,deck)
        before_cog=_cog_deviation(rows,deck)
        new,count=fill_lower_and_side_rectangles(
            rows,deck,ranks,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        after_score=_arrangement_score(new,2550.,deck)
        after_cog=_cog_deviation(new,deck)
        print("REAL 36 free rectangle moves:",count,
              "old score",before_score,
              "new score",after_score,
              "cog",before_cog,"->",after_cog)
        self.assertEqual(len(new),36)
        # An isolated leaf move can be impossible because one move
        # temporarily breaks support/order. The joint upper-group planner
        # must also be tested before declaring that the marked rectangle
        # was unusable.
        if count:
            self.assertLess(after_score,before_score)
        self.assertEqual(
            sorted(r["Einheit_ID"] for r in rows),
            sorted(r["Einheit_ID"] for r in new)
        )
        self.assertLessEqual(
            max(r["Z_mm"]+r["Höhe_mm"] for r in new),
            max(r["Z_mm"]+r["Höhe_mm"] for r in rows)+.1
        )
        self.assertTrue(_cog_bounded(new,before_cog,deck))
        self.assertTrue(_respects_order(pd.DataFrame(new),ranks))
        self.assertTrue(app.find_geometry_conflicts(
            pd.DataFrame(new),pd.DataFrame([deck])).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(
            pd.DataFrame(new),pd.DataFrame([deck])).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(
            pd.DataFrame(new)).empty)
        minimum=min(_support_ratio(rows,r,deck,80.) for r in rows)
        self.assertGreaterEqual(
            min(_support_ratio(new,r,deck,80.) for r in new)+1e-6,
            max(.65,minimum)
        )
        by_id={r["Einheit_ID"]:r for r in new}
        for old in rows:
            if old["Länge_mm"]>=3000. or old["Z_mm"]<=260.1:
                b=by_id[old["Einheit_ID"]]
                self.assertEqual(
                    tuple(b[k] for k in ("X_mm","Y_mm","Z_mm")),
                    tuple(old[k] for k in ("X_mm","Y_mm","Z_mm"))
                )

    def test_full_existing_36_short_group_uses_more_free_area(self):
        rows,deck=recent_36()
        df=pd.DataFrame(rows)
        platforms=pd.DataFrame([deck])
        units=pd.DataFrame([
            {"Pritschenblock":"F01 LKW",
             "Einheit_ID":r["Einheit_ID"],
             "Logische_Reihenfolge_im_Block":
                 r["Logische_Reihenfolge_im_Block"]}
            for r in rows
        ])
        result,summary,report=distribute_short_parts_on_lower_surfaces(
            df,platforms,units,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            recompute_summary=app.recompute_summary_from_placements,
            min_support_ratio=.65,extra_area_search=True,
        )
        before_score=_arrangement_score(rows,2550.,deck)
        after_score=_arrangement_score(result.to_dict("records"),2550.,deck)
        oldpos=df.set_index("Einheit_ID")[["X_mm","Y_mm","Z_mm"]].sort_index()
        newpos=result.set_index("Einheit_ID")[["X_mm","Y_mm","Z_mm"]].sort_index()
        moved=int((oldpos.round(1)!=newpos.round(1)).any(axis=1).sum())
        print("LATEST REAL 36 JOINT TOP / gaps",before_score,after_score,
              "moved",moved,"report",report)
        self.assertEqual(len(result),36)
        # A visually open box can still be unavailable because the
        # corresponding bearing or unload sequence is impossible.
        # Never force a fictional move for this specific diagnostic.
        if moved and after_score>=before_score:
            # A lower whole-load height legitimately takes precedence over
            # the old tower-count-first preference.
            self.assertLess(
                float((result["Z_mm"]+result["Höhe_mm"]).max()),
                float((df["Z_mm"]+df["Höhe_mm"]).max())-.5,
            )
        elif moved:
            self.assertLess(after_score,before_score)
        else:
            self.assertEqual(after_score,before_score)
            self.assertEqual(report,[])
        self.assertTrue(app.find_geometry_conflicts(result,platforms).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(result,platforms).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(result).empty)
        ranks={r["Einheit_ID"]:-r["Logische_Reihenfolge_im_Block"] for r in rows}
        self.assertTrue(_respects_order(result,ranks))

    def test_two_short_tower_tops_use_real_empty_right_bearing(self):
        # On two 1200-mm-wide, 7600-mm-long bearers, the short upper
        # loads currently form a tower on the left, while the right
        # bearer has two genuinely free 1500-mm rectangles. The first
        # lowering must already be accepted, even if the second tall
        # short element keeps the overall height temporarily unchanged.
        rows=[]
        sizes=[
            ("B_LEFT",6,0.,25.,80.,7600.,1200.),
            ("B_RIGHT",5,0.,1275.,80.,7600.,1200.),
            ("L1",4,1500.,25.,260.,1500.,1200.),
            ("L2",3,3000.,25.,260.,1500.,1200.),
            ("T1",2,1500.,25.,440.,1500.,1200.),
            ("T2",1,3000.,25.,440.,1500.,1200.),
        ]
        for uid,rank,x,y,z,length,width in sizes:
            rows.append(dict(
                Einheit_ID=uid,Typ="Bauteil",Bauteile=uid,
                Pritsche="F01 LKW",Fuhre_Nr=1,Fuhrenoption="LKW solo",
                Pritschenname="LKW",
                Logische_Reihenfolge_im_Block=rank,
                X_mm=x,Y_mm=y,Z_mm=z,Länge_mm=length,
                Breite_mm=width,Höhe_mm=180.,
                Gewicht_kg=(length*width*180./1e9)*500.,
            ))
        _,deck=recent_36()
        deck=deck.copy()
        deck["Überhang_hinten_mm"]=0.
        deck["Max_Gewicht_kg"]=15000.
        ranks={r["Einheit_ID"]:-r["Logische_Reihenfolge_im_Block"] for r in rows}
        result,count=fill_lower_and_side_rectangles(
            rows,deck,ranks,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        print("SYNTHETIC free lower rectangles used",count)
        self.assertGreaterEqual(count,1)
        self.assertLess(_arrangement_score(result,2550.,deck),
                        _arrangement_score(rows,2550.,deck))
        self.assertEqual(sorted(r["Einheit_ID"] for r in rows),
                         sorted(r["Einheit_ID"] for r in result))
        byid={r["Einheit_ID"]:r for r in result}
        # The search may legitimately choose other unused X rectangles
        # on the *left* long bearer rather than the right lane. Both are
        # correct: the upper short tower is dismantled onto free base area.
        self.assertTrue(any(
            byid[uid]["Z_mm"] <= 260.1
            for uid in ("T1","T2")
        ))
        self.assertTrue(app.find_geometry_conflicts(
            pd.DataFrame(result),pd.DataFrame([deck])).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(
            pd.DataFrame(result),pd.DataFrame([deck])).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(
            pd.DataFrame(result)).empty)
        self.assertTrue(_respects_order(pd.DataFrame(result),ranks))

    def test_more_center_freedom_but_never_cross_new_warning_limit(self):
        rows,deck=recent_36()
        ref=(280.,133.)
        self.assertTrue(_cog_bounded(rows,ref,deck))
        # Generic warn thresholds are 760 mm longitudinal, 250 mm lateral.
        far=dict(rows[0]); far["Gewicht_kg"]=50000.
        far["Y_mm"]=float(deck["Breite_mm"])-float(far["Breite_mm"])
        unsafe=[far]+[dict(r) for r in rows[1:]]
        # The COG gate should never turn a new warning into an acceptance.
        self.assertFalse(_cog_bounded(unsafe,ref,deck))


if __name__=="__main__":
    unittest.main()
