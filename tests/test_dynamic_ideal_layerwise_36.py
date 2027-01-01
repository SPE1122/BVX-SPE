"""Golden target based on user's approved ideal HTML: 36 parts, 14+ short
elements on the visually left lane and maximum transport height 1520mm.

This tests the actual mathematical planner (not a hard-coded arrangement).
All dimensions, ranks, geometry, mass and base support positions come from
the user's latest real 36-part diagnostic test fixture.
"""
import unittest
import pandas as pd

import verladeplanung_entwicklung as app
from loading_dynamic_layerwise import rebuild_short_upper_layers
from loading_dynamic_upper import distribute_short_parts_on_lower_surfaces
from loading_hybrid_compact import _support_ratio,_cog_deviation
from loading_shelf_search import _respects_order
from test_dynamic_short_roof_lower_real_36 import last_user_case


def _height(rows):
    return max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in rows)


def _left_short(rows, deck):
    width=float(deck["Breite_mm"])
    threshold=1.7*min(float(r["Länge_mm"]) for r in rows)
    return sum(
        float(r["Länge_mm"])<=threshold+.1
        and float(r["Y_mm"])+float(r["Breite_mm"])/2. >= width/2.
        for r in rows
    )


class IdealLayerwise36(unittest.TestCase):
    def _check_safety(self,rows,after,deck,ranks):
        self.assertEqual(len(rows),len(after))
        self.assertEqual(
            sorted(str(r["Einheit_ID"]) for r in rows),
            sorted(str(r["Einheit_ID"]) for r in after),
        )
        before={str(r["Einheit_ID"]):r for r in rows}
        actual={str(r["Einheit_ID"]):r for r in after}
        for uid,old in before.items():
            # Long bearing boards, source head and two real base layers
            # must not be modified to make a pretty 3D screenshot.
            if float(old["Länge_mm"])>2550. or float(old["Z_mm"])<=260.1:
                new=actual[uid]
                self.assertEqual(
                    tuple(float(old[k]) for k in ("X_mm","Y_mm","Z_mm")),
                    tuple(float(new[k]) for k in ("X_mm","Y_mm","Z_mm")),
                )
        df=pd.DataFrame(after)
        decks=pd.DataFrame([deck])
        self.assertTrue(_respects_order(df,ranks))
        self.assertTrue(app.find_geometry_conflicts(df,decks).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(df,decks).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(df).empty)
        baseline=min(_support_ratio(rows,r,deck,80.) for r in rows)
        current=min(_support_ratio(after,r,deck,80.) for r in after)
        self.assertGreaterEqual(current+1e-6,max(.65,baseline))
        oldc=_cog_deviation(rows,deck)
        newc=_cog_deviation(after,deck)
        self.assertLessEqual(newc[0],max(oldc[0],float(deck["Länge_mm"])*.1,250.)+.1)
        self.assertLessEqual(newc[1],max(oldc[1],float(deck["Breite_mm"])*.1,100.)+.1)

    def test_approved_ideal_is_reached_by_general_layerwise_algorithm(self):
        rows,deck,ranks=last_user_case()
        self.assertEqual(len(rows),36)
        self.assertEqual(_left_short(rows,deck),9)
        candidate,moves,details=rebuild_short_upper_layers(
            rows,deck,ranks,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        print("GOLDEN IDEAL direct",moves,details,
              "height",_height(candidate),
              "left",_left_short(candidate,deck),
              "cog",_cog_deviation(candidate,deck))
        self.assertGreaterEqual(moves,12)
        self.assertLessEqual(_height(candidate),1520.1)
        self.assertGreaterEqual(_left_short(candidate,deck),14)
        self._check_safety(rows,candidate,deck,ranks)

    def test_full_dynamic_postprocessor_selects_ideal_instead_of_legacy_towers(self):
        rows,deck,ranks=last_user_case()
        start=pd.DataFrame(rows)
        decks=pd.DataFrame([deck])
        units=pd.DataFrame([
            {"Einheit_ID":r["Einheit_ID"],
             "Pritschenblock":"F01 Anhänger",
             "Logische_Reihenfolge_im_Block":
                 r["Logische_Reihenfolge_im_Block"]}
            for r in rows
        ])
        final,summary,report=distribute_short_parts_on_lower_surfaces(
            start,decks,units,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            recompute_summary=app.recompute_summary_from_placements,
            min_support_ratio=.65,
        )
        result=final.to_dict("records")
        print("GOLDEN IDEAL integrated",report,
              "height",_height(result),"left",_left_short(result,deck))
        self.assertTrue(report)
        self.assertGreaterEqual(
            report[0].get("Lagenweise neu verteilte kurze Elemente",0),12
        )
        self.assertLessEqual(_height(result),1520.1)
        self.assertGreaterEqual(_left_short(result,deck),14)
        self._check_safety(rows,result,deck,ranks)


if __name__=="__main__":
    unittest.main()
