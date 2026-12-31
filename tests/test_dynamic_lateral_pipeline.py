"""End-to-end actual 36-part shape regression and postprocessor transparency.

CI captures original dynamic packing and verified compacted packing at the
only point where the development app calls the dynamic upper optimization.
A direct second-stage move must be tested with the *same reference* passed
by the app, not just the already improved 1700-mm plan.
"""
import unittest
from unittest.mock import patch

import pandas as pd
import verladeplanung_entwicklung as app
from loading_dynamic_upper import (
    distribute_short_parts_on_lower_surfaces,
    _fill_free_top_surfaces_across_lanes,
    _max_short_tower_depth,
)
from loading_hybrid_compact import _cog_deviation
from test_dynamic_layerwise_36 import _plan


class RealPipelineLateralTest(unittest.TestCase):
    def test_actual_app_flow_new_lateral_layer_is_observable(self):
        observed = {}
        def inspect(placements, platforms, units, **kwargs):
            compacted, summary, report = distribute_short_parts_on_lower_surfaces(
                placements, platforms, units, **kwargs
            )
            observed["before"] = placements.copy()
            observed["after"] = compacted.copy()
            observed["deck"] = platforms.iloc[0]
            observed["units"] = units.copy()
            observed["report"] = report
            old_group = placements.to_dict("records")
            new_group = compacted.to_dict("records")
            before_cog = _cog_deviation(old_group, platforms.iloc[0])
            after_cog = _cog_deviation(new_group, platforms.iloc[0])
            ranks = {
                str(r["Einheit_ID"]):-int(r["Logische_Reihenfolge_im_Block"])
                for _,r in units.iterrows()
            }
            (late_original, late_count_original) = _fill_free_top_surfaces_across_lanes(
                new_group,platforms.iloc[0],ranks,
                geometry=app.find_geometry_conflicts,
                support_chain=app._pinned_manual_support_chain_issues,
                physical=app._pinned_manual_physical_conflicts,
                min_ratio=.65,
                reference_rows=old_group,
            )
            (late_current, late_count_current) = _fill_free_top_surfaces_across_lanes(
                new_group,platforms.iloc[0],ranks,
                geometry=app.find_geometry_conflicts,
                support_chain=app._pinned_manual_support_chain_issues,
                physical=app._pinned_manual_physical_conflicts,
                min_ratio=.65,
                reference_rows=new_group,
            )
            observed["late_original"] = late_count_original
            observed["late_current"] = late_count_current
            print("PIPELINE ORIGINAL COG", before_cog, "COMPACTED COG", after_cog)
            print("PIPELINE LATERAL RECHECK with original",late_count_original,
                  "with compacted",late_count_current)
            print("PIPELINE DYNAMIC REPORT",report)
            return compacted,summary,report
        with patch(
            "loading_dynamic_upper.distribute_short_parts_on_lower_surfaces",
            side_effect=inspect,
        ):
            out, summary, decks, trips, units = _plan()
        self.assertEqual(len(out),36)
        self.assertTrue(observed["report"])
        self.assertEqual(
            sorted(observed["before"]["Einheit_ID"].astype(str)),
            sorted(out["Einheit_ID"].astype(str))
        )


if __name__=="__main__":
    unittest.main()
