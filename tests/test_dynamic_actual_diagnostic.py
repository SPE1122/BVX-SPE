"""Actual Dec 30 diagnostic input replay, with names anonymized.

Exact numeric values, column shapes, 22 rows, 3 fuhren options and 4
decks from the user's BVX diagnostic (4). This test covers the full
development-only dynamic planner, not just the low-level placement routine.
"""
import base64
import io
import json
import zlib
import unittest
import pandas as pd
import verladeplanung_entwicklung as app

_FIXTURE = "eNrFlt1u2zYUgF+FMLCrcYqof+0uwZKsa5qm9ZoAgwGBto9lzhJlUFRcuNib7DLP0Kve+cV6KNmy7CQY0ghYAIcSf77zL54vAxAy5WM4WXKlS2tS3g9+JYM3cgqf6VBvvk0W9JrnQM94pUFksspzUPQGN7+Z4rA4+SSFpjeqmImMvh+DmmWbh8kc6IeKZ0JvHjT9VIJKTrVWYlzpxKFXmweZQpLn9EyB0PXT75uv8/rhtsiqHGSSu/QSVmIy18kipZfnQ3qtrJsrenNGLxoJSe6MJKOMvj/7AyX/fcLobsA/z4tsy6bMceshsqltxTGLcCGwXEZPsyyFHI2nBuFbPhtJ5/Uwp4W5r4e5Lcx7DsZClx3D3Mh1UI/QsTwv7uAMxLGYE4+k/ywvsh/z4ihEXGx5zO/g/BrnMH8kg9fbGrS2hq+HhfuQPhtTN2C1pbbjt7QgCBDnxLEVRl1ejBDXCm0ERpR5e+AvTyK7CoZx7AfU9WMrsp0OEjnUwwBhDseHSKcHJLMPmW4fTHbI9PpgOodMvw+me8gM+mB6h8ywD6Z/yIz6YAaHzLgPZniU8nYf0OM66qOQ2FElsT5KyTkqJdZHLTlHtcT6KKYBJe1tXiy1KGR7n1/gRZtCCmOQeFeLQjU380U1VyCbvfROwBTUvMjw9h2LMuFZBmVyDyrjUzw21IprSAW2AlBO8Bze5jLFF+wHFvg0kn+qCvACvHp7R8oiK2j9fsuV4FIDOaWjwbmQBJctcgdSEmlud1KLIUtelpqSlVBTgjaQlWkMFCiyoxFQa6hSbY0GKFOUSwHZChSCl2rzbQZyKx8/23JeNxhqXaVP6PBXlc74vIaRn0m7mZIZalKSFDS6xGy+xHENkqDPNl+1SDUqpdATRoOtMJeeVrNMgDn/WNKwwC5KodtkuSwUWicrRdCfK8B5YyL6YLYPTMPtBnGZcT0rVL4PYzdeGEeNgcBofQSBw6zAnNjPStO11XFH1JM91zv+OWn7LvPSabjOUSs80LzvmGZh8y/2eHMu0+S+ULI+up+aC7Rdmrm36AVMpXUCqkRpV7wRjgmQmcf1SjSqm4X6wG8KzHtsJybhqrHeZ1Z7iu+y3hz4WBmD+EKL++ZZTsVkAe2SnBfQmLZTf2f6WSWnCa9mCU7mPDMpjopjqCR9Z8ZSJ6bz1etxs/+n2jkmUtjH7o3duvSZ1RKPZug9XDc5guqrZAwiuW3qCUMrUUucwrSZLErjZ+Py/eahycMURrKtp7q0mjwLA9t8Ghy/GaJ6YPhWj82wm8Kh7ps88++CZyUcFBDdTzOnA21luf4WZn71zDXmsSy0yWPUmexUHsmD0vtPdZ1H6v5vuna+Gi/TeDvzI0ofSXyJ6u1Hhx1/gJ7U2yjZ0btZc388NY5kvkDzwT/fATDgMeM="


def _inputs():
    raw = json.loads(zlib.decompress(base64.b64decode(_FIXTURE)).decode("utf-8"))
    def csv(name):
        return pd.read_csv(io.StringIO(raw[name]), keep_default_na=False)
    parts = csv("eingabe/parts.csv")
    options = csv("eingabe/options.csv")
    platforms = csv("eingabe/platforms.csv")
    for df in (options, platforms):
        for col in (
            "Freigegeben", "Wiederholen_bis_alles_verladen",
            "Freigabe", "Drehen_90_erlaubt", "Runge_aktiv",
            "Breite_Bund_auf_schmal_verhindern",
            "Auflager_bei_Verladeplanung_beruecksichtigen",
        ):
            if col in df:
                df[col] = df[col].astype(str).str.lower().eq("true")
    standards = {
        "Holzdichte": 500.0,
        "Max_Bundgewicht": 2500.0,
        "Standard_Kantholz_erste_Lage": 80.0,
        "Standard_Einlage_zwischen_Lagen": 40.0,
        "Standard_Einlage_allgemein": 0.0,
        "Längenversatz_je_Lage": 100.0,
    }
    return parts, options, platforms, standards


class DiagnosticActualTest(unittest.TestCase):
    def test_real_22_parts_dynamic_loads_in_one_or_more_fuhren(self):
        parts, options, platforms, standards = _inputs()
        self.assertEqual((len(parts), len(options), len(platforms)), (22, 3, 4))
        parts = parts.sort_values("Bauteilnummer", ascending=True, kind="stable").reset_index(drop=True)
        placements, summary, used, log, units = app.create_variant_a_loading_plan(
            parts, options, platforms, standards,
            allow_beside=True, allow_stack=True, allow_rotation=False,
            center_geometric=True, max_fuhren=50,
            use_bundles=False, max_bundle_weight=2500.0,
            bundle_spacer_height=40.0, general_spacer_height=0.0,
            same_height=True, same_width=False, same_quality=False,
            same_profile=False, label_attr="Bauteilnummer",
            same_attrs=["Höhe_mm"], bundle_order_flex_percent=0.0,
            prevent_wide_on_narrow=True, min_support_width_ratio=.35,
            max_unsupported_length_percent=0.0,
            max_unsupported_side_percent=0.0,
            fuhre_split_attr="Aus", fill_remainder_next_group=False,
            prefer_stable_option=True, dynamic_length_compare=True,
            enable_area_search=False, prefer_support_quality=True,
            enable_multilayer_compaction=False, avoid_unnecessary_overhang=False,
        )
        real = placements.loc[
            placements["Typ"].apply(app._is_real_load_type_value)
            & ~placements["Pritsche"].astype(str).eq("NICHT VERLADEN")
        ].copy()
        print("Exact diagnostic replay: loaded", len(real),
              "trips",len(log), "decks",len(used))
        self.assertEqual(len(real), 22, "Uploaded Educa diagnostic 0-load bug remains")
        self.assertEqual(len(units),22)
        self.assertTrue(app.find_geometry_conflicts(placements, used).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(placements, used).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(placements).empty)


if __name__ == "__main__":
    unittest.main()
