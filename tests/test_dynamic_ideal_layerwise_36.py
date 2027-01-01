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

    def test_latest_live_diagnostic_after_old_compaction_can_still_rebuild(self):
        # The user's Jan-01 diagnostic already contains five accepted
        # earlier moves. A golden test on the previous untouched 1700-mm
        # geometry was insufficient: here are the exact changed X/Y/Z
        # positions from the latest live Streamlit output.
        rows,deck,ranks=last_user_case()
        updates={
            "E0002":(7111.,1270.,800.),
            "E0003":(2100.,25.,1520.),
            "E0004":(3600.,25.,1520.),
            "E0005":(5100.,25.,1520.),
            "E0006":(6600.,25.,1520.),
        }
        for row in rows:
            if row["Einheit_ID"] in updates:
                row["X_mm"],row["Y_mm"],row["Z_mm"]=updates[row["Einheit_ID"]]
        self.assertEqual(_height(rows),1700.)
        self.assertEqual(_left_short(rows,deck),10)
        improved,moved,stats=rebuild_short_upper_layers(
            rows,deck,ranks,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        print("LATEST LIVE 36 REPACK",moved,stats,_height(improved),
              _left_short(improved,deck))
        self.assertGreaterEqual(moved,12)
        self.assertLessEqual(_height(improved),1520.1)
        self.assertGreaterEqual(_left_short(improved,deck),14)
        self._check_safety(rows,improved,deck,ranks)

    def test_complete_app_run_chooses_second_layerwise_pass(self):
        # This was the missing coverage. The Streamlit app enters the
        # dynamic postprocessor with a RAW 2240-mm packing, not the
        # already-safe 1700-mm packing used in the earlier golden test.
        # First safe compaction -> 1700, then a second whole upper-group
        # rebuild -> 1520 must both occur in the same actual invocation.
        from test_dynamic_layerwise_36 import _plan
        placements,summary,platforms,logs,units=_plan()
        rows=placements.to_dict("records")
        deck=platforms.iloc[0]
        report=placements.attrs.get("dynamic_layered_report",[])
        print("LATEST FULL STREAMLIT INPUT END-TO-END",
              _height(rows),_left_short(rows,deck),report)
        self.assertEqual(len(placements),36)
        self.assertEqual(len(platforms),1)
        self.assertEqual(len(logs),1)
        self.assertLessEqual(_height(rows),1520.1)
        self.assertGreaterEqual(_left_short(rows,deck),14)
        self.assertTrue(any(
            line.get("Lagenweise neu verteilte kurze Elemente",0)>=12
            for line in report
        ))
        self.assertTrue(app.find_geometry_conflicts(placements,platforms).empty)
        self.assertTrue(
            app._pinned_manual_support_chain_issues(placements,platforms).empty
        )
        self.assertTrue(app._pinned_manual_physical_conflicts(placements).empty)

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
