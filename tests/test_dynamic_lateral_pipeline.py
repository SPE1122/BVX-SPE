"""Regression: side-fill must survive the COMPLETE 36-unit loading pipeline.

A standalone direct placement test passed in PR #30, but a real Streamlit
diagnostic from commit 8aa6d18 confirmed the actual output was byte-for-byte
unchanged. This compares both full app paths, and exercises the real center
of gravity limit instead of mocking the safety validation.
"""
import unittest
from unittest.mock import patch

import pandas as pd
import verladeplanung_entwicklung as app
from loading_dynamic_upper import (
    _max_short_tower_depth, _short_tower_depths,
)
from test_dynamic_layerwise_36 import _plan


class RealPipelineLateralTest(unittest.TestCase):
    def test_full_36_unit_plan_shows_lateral_move_to_left_top(self):
        # Reproduce the previous production output exactly: same dynamic
        # candidate, same compacting, but without the new lateral stage.
        # Baseline disables *both* post-pack upper area passes. The
        # newer rectangle stage may find the same better final position
        # even if the older same-level lateral stage does not, and
        # should not be falsely called a regression.
        with patch(
            "loading_dynamic_upper._fill_free_top_surfaces_across_lanes",
            side_effect=lambda rows, deck, ranks, **k: (rows, 0),
        ), patch(
            "loading_dynamic_surface_fill.fill_lower_and_side_rectangles",
            side_effect=lambda rows, deck, ranks, **k: (rows, 0),
        ), patch(
            "loading_dynamic_layerwise.rebuild_short_upper_layers",
            side_effect=lambda rows, deck, ranks, **k: (rows, 0, {}),
        ):
            before, _, before_decks, before_trips, before_units = _plan()
        after, _, decks, trips, units = _plan()

        first = before.set_index("Einheit_ID").sort_index()
        final = after.set_index("Einheit_ID").sort_index()
        moved = (
            first[["X_mm","Y_mm","Z_mm"]].round(1)
            != final[["X_mm","Y_mm","Z_mm"]].round(1)
        ).any(axis=1)
        report = after.attrs.get("dynamic_layered_report", [])
        print("FULL 36 PIPELINE lateral moved", int(moved.sum()),
              "report", report)
        self.assertEqual(len(before),36)
        self.assertEqual(len(after),36)
        self.assertTrue(report)
        self.assertGreater(
            int(report[0].get("Lagenweise neu verteilte kurze Elemente",0))
            + int(report[0]["Seitlich umverteilte obere Elemente"])
            + int(report[0]["Freie Rechteckflächen genutzt"]),0,
            "No full upper-layer or lateral stage changed the plan",
        )
        self.assertGreater(int(moved.sum()),0)
        self.assertEqual(
            sorted(before.Einheit_ID.astype(str)),
            sorted(after.Einheit_ID.astype(str)),
        )
        self.assertEqual(len(decks),len(before_decks))
        self.assertEqual(len(trips),len(before_trips))
        self.assertLessEqual(
            float((after.Z_mm+after["Höhe_mm"]).max()),
            float((before.Z_mm+before["Höhe_mm"]).max())+.1,
        )
        for _, old in before.iterrows():
            if old["Länge_mm"] > 2550. or old["Z_mm"] <= 260.1:
                newer = final.loc[old["Einheit_ID"]]
                self.assertEqual(
                    tuple(float(newer[k]) for k in ("X_mm","Y_mm","Z_mm")),
                    tuple(float(old[k]) for k in ("X_mm","Y_mm","Z_mm")),
                )
        self.assertTrue(app.find_geometry_conflicts(after,decks).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(after,decks).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(after).empty)
        # The real UI warns above 10% of deck width, or 100mm minimum;
        # do not create a new centerline warning as a result of side fill.
        deck = decks.iloc[0]
        y_mid = float(deck["Breite_mm"]) / 2.
        total_weight = float(after["Gewicht_kg"].sum())
        y_cog = float(
            ((after["Y_mm"]+after["Breite_mm"]/2.)*
             after["Gewicht_kg"]).sum()/total_weight
        )
        self.assertLessEqual(
            abs(y_cog-y_mid),
            max(100.,float(deck["Breite_mm"])*.1)+1.,
        )


if __name__ == "__main__":
    unittest.main()
