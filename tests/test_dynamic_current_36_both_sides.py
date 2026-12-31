"""Current 36-part diagnostic: redistribute the entire top across two lanes.

Anonymized geometry, weights and ranks from the actual user diagnosis
(2026-12-31, 36 parts, 1 trailer, 1700 mm height, 5-high short tower).
This regression checks the genuine X/Y/Z output, not an artificial
screenshot or only the overall loading height.
"""
import base64
import json
import unittest
import zlib

import pandas as pd
import verladeplanung_entwicklung as app
from loading_dynamic_upper import (
    _max_short_tower_depth,
    _short_on_short_links,
    _rebuild_upper_layer,
)
from loading_hybrid_compact import _support_ratio
from loading_shelf_search import _respects_order

_DATA = "eNqd1dGtgzAMBdBd+h0h24mdZIA3RdX91+gNKSmJ9ITLVyni1GBf0+fz8UcU7RGiBSGijQKzbBpKO4zG3M6QaPvYz0mtW3mFDhVQB4zmlwkyBc39sh9KRsA44C8lBVLmkmIuyZC81HRSAqW5tT4p9YHvgW2X+0UptcPy+S3pHzvMOW92wAJYJmjighkwT7CQCyI/YhOsxQWRH9EJMptLIj+SgmUzdPQzkt4f1m7OjWVJm6bDYpzCYyZ9HPNQJH7LRq1bHnUxT6HF9rqXljFRrovto7m2GCqXxfbpXFvMlfNia/E9L9ZN4pjQZ8+dfcbCiWBzblhGpPj7SpJzNg58vmlOdUsDI1aseJBbGMniFAqfMjnf9P8UzeIYzG5Q9IrxcrpTFXFmHqtwjtW1RZyZFttjdWkJca4L7am6pkhzWah3PoQ05zUYzlYRUmVrLrwWodJjtiz6k21/Wmtd9Y2I2hYFpfMSeWlLRjCdbtlrsQbLFlzK1xuHs5/T"


def current_user_case():
    raw = json.loads(zlib.decompress(base64.b64decode(_DATA)).decode())
    rows = []
    for id_, rank, x, y, z, length, width, height, weight in raw:
        rows.append(dict(
            Einheit_ID=id_, Bauteile=id_, Typ="Bauteil",
            Logische_Reihenfolge_im_Block=int(rank),
            X_mm=float(x), Y_mm=float(y), Z_mm=float(z),
            Länge_mm=float(length), Breite_mm=float(width),
            Höhe_mm=float(height), Gewicht_kg=float(weight),
            Pritsche="F01 Anhänger", Fuhre_Nr=1,
            Fuhrenoption="Anhängerzug", Pritschenname="Anhänger",
        ))
    deck = pd.Series(dict(
        Pritsche="F01 Anhänger", Fuhre_Nr=1, Fuhrenoption="Anhängerzug",
        Pritschenname="Anhänger",
        Länge_mm=7600., Breite_mm=2500., Max_Höhe_mm=2800.,
        Max_Gewicht_kg=12000., Eigengewicht_Pritsche_kg=1000.,
        Überhang_hinten_mm=2000., Überhang_vorne_mm=0.,
        Kantholz_erste_Lage_mm=80.,
        Einlage_zwischen_Lagen_mm=40., Einlage_allgemein_mm=0.,
        Auflager_bei_Verladeplanung_beruecksichtigen=True,
        Auflager_Strenge="Nur notwendige Auflager",
        Runge_aktiv=False,
    ))
    deck["Mindest_Stützbreite_%"] = 35.
    deck["Max_freier_Überhang_Länge_%"] = 0.
    deck["Max_freier_Überhang_seitlich_%"] = 0.
    return rows, deck


class BothSidesUpperLayerTests(unittest.TestCase):
    def test_current_36_parts_fewer_high_towers_both_sides(self):
        rows, deck = current_user_case()
        ranks = {r["Einheit_ID"]:-r["Logische_Reihenfolge_im_Block"] for r in rows}
        short_limit=2550.
        initial_depth = _max_short_tower_depth(rows, short_limit)
        self.assertGreaterEqual(initial_depth,4)
        initial_min = min(_support_ratio(rows,r,deck,80.) for r in rows)
        before_height=max(r["Z_mm"]+r["Höhe_mm"] for r in rows)
        self.assertEqual(before_height,1700.)

        result, moved = _rebuild_upper_layer(
            rows,deck,ranks,
            geometry=app.find_geometry_conflicts,
            support_chain=app._pinned_manual_support_chain_issues,
            physical=app._pinned_manual_physical_conflicts,
            min_ratio=.65,
        )
        height=max(r["Z_mm"]+r["Höhe_mm"] for r in result)
        depth=_max_short_tower_depth(result,short_limit)
        print("USER 36 CURRENT: max tower",initial_depth,"->",depth,
              "max height",before_height,"->",height,"moved",moved,
              "links",_short_on_short_links(rows,short_limit),"->",
              _short_on_short_links(result,short_limit))
        self.assertGreaterEqual(moved,5)
        self.assertLessEqual(depth,3, "Tall short-element tower remains")
        self.assertLessEqual(height,before_height+.1)
        self.assertEqual(sorted(r["Einheit_ID"] for r in rows),
                         sorted(r["Einheit_ID"] for r in result))
        by_id = {r["Einheit_ID"]:r for r in result}
        for source in rows:
            if source["Länge_mm"]>2550. or source["Z_mm"]<=260.1:
                updated=by_id[source["Einheit_ID"]]
                self.assertEqual(
                    (updated["X_mm"],updated["Y_mm"],updated["Z_mm"]),
                    (source["X_mm"],source["Y_mm"],source["Z_mm"]),
                )
        self.assertTrue(_respects_order(pd.DataFrame(result),ranks))
        self.assertTrue(app.find_geometry_conflicts(
            pd.DataFrame(result),pd.DataFrame([deck])).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(
            pd.DataFrame(result),pd.DataFrame([deck])).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(
            pd.DataFrame(result)).empty)
        self.assertGreaterEqual(
            min(_support_ratio(result,r,deck,80.) for r in result)+1e-6,
            initial_min,
        )


if __name__=="__main__":
    unittest.main()
