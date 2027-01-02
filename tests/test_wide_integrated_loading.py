"""Anonymized two-deck regression: wide single tower versus flat pairs."""
import unittest
import pandas as pd

import verladeplanung_entwicklung as app
from loading_area_search import _metrics, _matches_placement_weights, try_balanced_wide_pairs
from loading_shelf_search import _respects_order

SIZES_1 = [(4560, 1733, 120), (4560, 1733, 120), (4560, 2269, 120), (4560, 2269, 120), (4560, 2228, 120), (4560, 1774, 120), (4560, 1774, 120), (4560, 1774, 120), (4560, 1774, 120), (4540, 1774, 120), (4540, 1691, 120), (4560, 1939, 120), (4560, 1939, 120), (4560, 2269, 120), (4560, 2228, 120), (4560, 2269, 120), (4583, 1898, 120), (4560, 1856, 120), (4560, 1774, 120), (4560, 1774, 120)]
SIZES_2 = [(1360, 1196, 120), (1360, 1073, 120), (1600, 1238, 120), (4020, 1691, 120), (4560, 1815, 120), (4020, 1444, 120), (4560, 1444, 120), (4020, 1568, 120), (4560, 1691, 120), (4560, 1568, 120), (4020, 1568, 120), (4020, 1650, 120), (4560, 1733, 120), (4020, 1485, 120), (4560, 1485, 120), (4020, 1980, 120), (4560, 1485, 120), (4560, 1526, 120), (2960, 990, 120), (4020, 1774, 120), (4560, 1526, 120), (4560, 1485, 120), (4020, 1650, 120), (2125, 1196, 120), (1360, 1238, 120), (1360, 1361, 120), (4560, 1733, 120), (4560, 1485, 120), (4020, 1485, 120), (4020, 1526, 120), (4560, 1650, 120), (4560, 1609, 120), (4020, 1609, 120), (4020, 2021, 120), (4020, 1238, 120), (4020, 2021, 120), (4560, 2021, 120), (4560, 1238, 120), (4560, 2021, 120)]


def frames(all_options=False):
    parts = []
    for pb, sizes in enumerate((SIZES_1, SIZES_2), 1):
        for l, w, h in sizes:
            i = len(parts)+1
            volume = l*w*h/1e9
            parts.append({"Index": i, "Stück": 1, "Bauteilnummer": f"E{i}",
                          "Name": "Testelement", "PartId": "", "Pak/Unit": f"E{i}",
                          "Profil": "", "Oberfläche": "", "Qualität": "",
                          "User_Attribut_2": "", "Länge_mm": float(l),
                          "Breite_mm": float(w), "Höhe_mm": float(h),
                          "Volumen_m3": round(volume, 5), "Gewicht_kg": round(volume*450, 3),
                          "GES": "Test", "Nr.PL": i, "PB": f"Gruppe{pb}",
                          "Fläche_m2": round(l*w/1e6,3)})
    options = pd.DataFrame([{"Freigegeben": True, "Priorität": 3, "Fuhrenoption": "Auflieger",
                             "Wiederholen_bis_alles_verladen": True, "Strategie": "Variante A",
                             "Beschreibung": "", "Bemerkung": ""}])
    platforms = pd.DataFrame([{"Fuhrenoption": "Auflieger", "Pritschen_Reihenfolge": 1,
        "Pritschenname": "Auflieger", "Freigabe": True, "Länge_mm": 7600.,
        "Breite_mm": 2500., "Max_Höhe_mm": 2800., "Max_Gewicht_kg": 20000.,
        "Eigengewicht_Pritsche_kg": 1000., "Überhang_vorne_mm": 500.,
        "Überhang_hinten_mm": 3500., "Kantholz_erste_Lage_mm": 80.,
        "Einlage_zwischen_Lagen_mm": 40., "Drehen_90_erlaubt": False,
        "Bemerkung": "", "Einlage_allgemein_mm": 0., "Runge_aktiv": False,
        "Rungendicke_mm": 120., "Rungenhoehe_mm": 2500., "Pritsche": "Auflieger",
        "Breite_Bund_auf_schmal_verhindern": True, "Mindest_Stützbreite_%": 35.,
        "Max_freier_Überhang_Länge_%": 0., "Max_freier_Überhang_seitlich_%": 0.,
        "Auflager_bei_Verladeplanung_beruecksichtigen": True,
        "Auflager_Strenge": "Nur notwendige Auflager"}])
    standards = {"Holzdichte": 450., "Max_Bundgewicht": 2500.,
                 "Standard_Kantholz_erste_Lage": 80., "Standard_Einlage_zwischen_Lagen": 40.,
                 "Standard_Einlage_allgemein": 0., "Längenversatz_je_Lage": 100.,
                 "Abstand_zwischen_Einheiten": 0.}
    if all_options:
        option_row = options.iloc[0].to_dict()
        options = pd.DataFrame([
            dict(option_row, Fuhrenoption="Anhängerzug", Priorität=1),
            dict(option_row, Fuhrenoption="LKW solo", Priorität=2),
            option_row])
        deck = platforms.iloc[0].to_dict()
        def vehicle(option, name, order, weight, rear):
            return dict(deck, Fuhrenoption=option, Pritschen_Reihenfolge=order,
                        Pritschenname=name, Pritsche=name, Max_Gewicht_kg=weight,
                        Überhang_vorne_mm=0., Überhang_hinten_mm=rear)
        platforms = pd.DataFrame([
            vehicle("LKW solo","LKW",2,15000.,1500.),
            vehicle("Anhängerzug","LKW",2,12000.,0.),
            vehicle("Anhängerzug","Anhänger",1,12000.,2000.),
            deck])
    return pd.DataFrame(parts), options, platforms, standards


class WideIntegratedRegression(unittest.TestCase):
    def test_per_unit_rounding_does_not_reject_complete_load(self):
        source = pd.DataFrame({"Einheit_ID": ["E1","E2","E3","E4"],
                               "Gewicht_kg": [100.004]*4})
        committed = source.copy()
        committed["Gewicht_kg"] = [100.0]*4
        self.assertFalse(_matches_placement_weights(committed, source))
        self.assertTrue(_matches_placement_weights(committed, source, rounded=True))
        committed.loc[0,"Gewicht_kg"] = 99.99
        self.assertFalse(_matches_placement_weights(committed, source, rounded=True))

    def test_only_wide_mode_activates_area_and_flexible_compare(self):
        # Deliberately leave both additional settings off, as in the new UI.
        parts, options, platforms, standards = frames()
        placed, summary, used, logs, units = app.create_variant_a_loading_plan(
            parts, options, platforms, standards, allow_beside=True, allow_stack=True,
            allow_rotation=False, use_bundles=False, same_height=True,
            same_attrs=["Höhe_mm"], max_bundle_weight=2500., fuhre_split_attr="PB",
            min_support_width_ratio=.35, prefer_stable_option=True,
            prefer_length_before_stack=True, wide_integrated_compare=True,
            flexible_width_compare=False, enable_area_search=False)
        self.assertEqual(len(used), 2)
        real = placed.loc[placed.Typ.eq("Bauteil")]
        self.assertEqual(real.Anzahl_Bauteile.sum(), 59)
        self.assertEqual(real.Einheit_ID.nunique(), 59)
        self.assertNotIn("NICHT VERLADEN", real.Pritsche.tolist())
        for i, (_, deck) in enumerate(used.iterrows()):
            r = real.loc[real.Pritsche.eq(deck.Pritsche)]
            with self.subTest(deck=deck.Pritsche):
                m = _metrics(r, deck)
                self.assertEqual(len(r), (20,39)[i])
                self.assertLessEqual(m["height"], (1400.,2240.)[i]+.1)
                self.assertGreaterEqual((r.Z_mm<=80.1).sum(), 2)
                self.assertLessEqual(m["x"], 152.)
                self.assertLessEqual(m["y"], 1.)
                ids = r.sort_values("Logische_Reihenfolge_im_Block",ascending=False).Einheit_ID
                self.assertTrue(_respects_order(r,{str(v):j for j,v in enumerate(ids)}))
        self.assertTrue(app.find_geometry_conflicts(placed,used).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(placed,used).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(placed).empty)
        self.assertTrue(app.compute_loading_warnings(placed,used).empty)


    def test_no_split_equal_payload_with_overhang_screen(self):
        from loading_load_resultant import resultant_issues
        parts, options, platforms, standards = frames()
        placed, summary, used, logs, units = app.create_variant_a_loading_plan(
            parts, options, platforms, standards, allow_beside=True, allow_stack=True,
            allow_rotation=False, use_bundles=False, same_height=True,
            same_attrs=["Höhe_mm"], max_bundle_weight=2500., fuhre_split_attr="Aus",
            min_support_width_ratio=.35, prefer_stable_option=True,
            prefer_length_before_stack=True, wide_integrated_compare=True,
            flexible_width_compare=False, enable_area_search=False)
        self.assertEqual(len(used), 2)
        real = placed.loc[placed.Typ.eq("Bauteil")]
        self.assertEqual(len(real), 59)
        self.assertEqual(real.Einheit_ID.nunique(), 59)
        self.assertEqual(real.sort_values("Einheit_ID").Bauteile.tolist(),
                         parts.Bauteilnummer.tolist())
        weights = real.groupby("Pritsche").Gewicht_kg.sum()
        self.assertLess(weights.max()-weights.min(), 500.)
        self.assertLessEqual((real.Z_mm+real.Höhe_mm).max(), 2200.)
        for _, deck in used.iterrows():
            floor = real.loc[real.Pritsche.eq(deck.Pritsche) &
                             (real.Z_mm <= 80.1) &
                             (real.Länge_mm >= .35 * float(deck.Länge_mm))]
            self.assertGreaterEqual(len(floor), 2, f"{deck.Pritsche}: zwei lange Grundstapel")
        self.assertTrue(app.compute_loading_warnings(placed, used).empty)
        self.assertTrue(app.find_geometry_conflicts(placed, used).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(placed, used).empty)
        for _, deck in used.iterrows():
            self.assertFalse(resultant_issues(real.loc[real.Pritsche.eq(deck.Pritsche)], deck))

    def test_no_split_wide_standard_path_also_uses_two_long_foundations(self):
        parts, options, platforms, standards = frames()
        # Match the importer's rounded m² -> m³ -> kg calculation (instead
        # of the raw dimensional volume above) and its repeated montage rank.
        # Tiny mass differences can otherwise mask centre/resultant boundary
        # cases in the diagnosed input, especially under pandas 3.
        parts["Volumen_m3"] = (parts["Fläche_m2"] * parts["Höhe_mm"] / 1000).round(5)
        parts["Gewicht_kg"] = (parts["Volumen_m3"] * 450).round(3)
        parts.loc[:16, "Nr.PL"] += 1
        placed, summary, used, logs, units = app.create_variant_a_loading_plan(
            parts, options, platforms, standards, allow_beside=True, allow_stack=True,
            allow_rotation=False, use_bundles=False, same_height=True,
            same_attrs=["Höhe_mm"], max_bundle_weight=2500., fuhre_split_attr="Aus",
            min_support_width_ratio=.35, prefer_stable_option=True,
            prefer_length_before_stack=False, wide_integrated_compare=True,
            flexible_width_compare=True, enable_area_search=True,
            prefer_support_quality=True)
        self.assertEqual(len(used), 2)
        real = placed.loc[placed.Typ.eq("Bauteil")]
        self.assertEqual(len(real), 59)
        self.assertEqual(real.Einheit_ID.nunique(), 59)
        self.assertLessEqual((real.Z_mm+real.Höhe_mm).max(), 2200.)
        weights = real.groupby("Pritsche").Gewicht_kg.sum()
        self.assertLess(weights.max()-weights.min(), 500.)
        for _, deck in used.iterrows():
            floor = real.loc[real.Pritsche.eq(deck.Pritsche) &
                             (real.Z_mm <= 80.1) &
                             (real.Länge_mm >= .35 * float(deck.Länge_mm))]
            self.assertGreaterEqual(len(floor), 2)
        self.assertTrue(app.compute_loading_warnings(placed, used).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(placed, used).empty)

    def test_running_streamlit_loads_changed_development_source(self):
        import importlib
        import os
        import sys
        import tempfile
        from pathlib import Path
        from bvx_auswertung_streamlit import _load_current_development_module

        with tempfile.TemporaryDirectory() as directory:
            name = "_bvx_test_runtime_revision"
            source = Path(directory) / (name + ".py")
            source.write_text('WIDE_LAYOUT_REVISION = "2027-01-02.4"\n', encoding="utf-8")
            sys.path.insert(0, directory)
            try:
                previous = importlib.import_module(name)
                self.assertEqual(previous.WIDE_LAYOUT_REVISION, "2027-01-02.4")
                # Exercise the actual bug: same interpreter, same file size,
                # same mtime, but the deployed source has changed.
                original_stat = source.stat()
                source.write_text('WIDE_LAYOUT_REVISION = "2027-01-02.5"\n', encoding="utf-8")
                os.utime(source, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
                current = _load_current_development_module(name)
                self.assertEqual(current.WIDE_LAYOUT_REVISION, "2027-01-02.5")
                current.test_marker = object()
                marker = current.test_marker
                with __import__("unittest.mock", fromlist=["patch"]).patch(
                    "importlib.reload", side_effect=AssertionError("unchanged source reloaded")
                ):
                    self.assertIs(_load_current_development_module(name).test_marker, marker)
            finally:
                sys.path.remove(directory)
                sys.modules.pop(name, None)

    def test_free_end_and_unloading_resultant(self):
        from loading_load_resultant import resultant_issues
        from loading_weight_balance import balanced_counts
        def row(uid, x, z, l, mass, rank):
            return {"Einheit_ID": uid, "Typ": "Bauteil", "X_mm": x, "Y_mm": 0.,
                    "Z_mm": z, "Länge_mm": l, "Breite_mm": 100., "Höhe_mm": 10.,
                    "Gewicht_kg": mass, "Logische_Reihenfolge_im_Block": rank}
        deck = {"Kantholz_erste_Lage_mm": 0., "Überhang_hinten_mm": 0.,
                "Länge_mm": 200., "Breite_mm": 100.}
        lower = row("lower", 40., 0., 60., 100., 4)
        carrier = row("carrier", 0., 10., 100., 10., 3)
        left = row("left", 0., 20., 50., 20., 2)
        right = row("right", 80., 20., 20., 20., 1)
        self.assertFalse(resultant_issues([lower, carrier, left, right], deck, unloading=False))
        issue = resultant_issues([lower, carrier, left, right], deck)
        self.assertEqual(issue[0][:2], ("carrier", 1))
        outboard = row("outboard", 0., 20., 30., 10., 2)
        self.assertEqual(resultant_issues([lower, carrier, outboard, right], deck)[0][1],
                         "freier Überhang")
        self.assertEqual(balanced_counts([1.]*10, [6., 6.], [6,4])[0], (5,5))
        self.assertEqual(balanced_counts([1.]*10, [10., 10.], [5,5]), [])

    def test_multiple_released_vehicles_do_not_force_third_deck(self):
        parts, options, platforms, standards = frames(all_options=True)
        placed, summary, used, logs, units = app.create_variant_a_loading_plan(
            parts, options, platforms, standards, allow_beside=True, allow_stack=True,
            allow_rotation=False, use_bundles=False, same_height=True,
            same_attrs=["Höhe_mm"], max_bundle_weight=2500., fuhre_split_attr="PB",
            min_support_width_ratio=.35, prefer_stable_option=True,
            wide_integrated_compare=True, flexible_width_compare=False, enable_area_search=False)
        self.assertEqual(len(used), 2)
        self.assertEqual(logs.Fuhrenoption.tolist(), ["Auflieger", "Auflieger"])
        self.assertEqual(logs.Bauteile.tolist(), [20,39])
        self.assertLessEqual(summary.iloc[0]["Höhe genutzt_mm"], 1400.)
        self.assertLessEqual(summary.iloc[1]["Höhe genutzt_mm"], 2240.)
        self.assertTrue(app.compute_loading_warnings(placed,used).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(placed,used).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(placed).empty)

    def test_exposed_mixed_bundle_shorts_spread_without_moving_foundations(self):
        from loading_wide_short_bundles import spread_short_bundle_tops
        from loading_load_resultant import resultant_issues
        from pdf_bundle_display import member_contact_faces
        from loading_wide_short_bundles import _coverage, _rect
        parts, _, platforms, _ = frames()
        # Anonymized exact second-deck block with three upper short members.
        parts = parts.iloc[27:].reset_index(drop=True)
        parts["Volumen_m3"] = (parts["Fläche_m2"]*parts["Höhe_mm"]/1000).round(5)
        parts["Gewicht_kg"] = (parts["Volumen_m3"]*450).round(3)
        deck = platforms.iloc[0].copy()
        deck["Pritsche"], deck["Fuhre_Nr"] = "F02 Auflieger", 2
        decks = pd.DataFrame([deck])
        def build(rows,bund):
            return app.build_loading_units(rows,2500.,bund,40.,0.,False,False,False,False)
        blocks = [3,4,4,5,5,3,4,4]
        locations = [(7040.,404.5,1760.), (7040.,383.5,1240.),
                     (7040.,260.,720.), (7040.,363.,80.),
                     (2380.,383.5,1520.), (2380.,425.,1120.),
                     (2380.,239.5,600.), (2380.,239.5,80.)]
        records, positions, cursor = [], [], 0
        for i,(n,xyz) in enumerate(zip(blocks,locations),1):
            u=build(parts.iloc[cursor:cursor+n],True).iloc[0].to_dict()
            cursor+=n
            u.update(Einheit_ID=f"B{i:04d}",Pritschenblock=deck.Pritsche,
                     Logische_Reihenfolge_im_Block=i,Bundbildung="Regression")
            records.append(u)
            positions.append(dict(u,Pritsche=deck.Pritsche,Pritschenname=deck.Pritschenname,
                    Fuhre_Nr=2,Fuhrenoption=deck.Fuhrenoption,X_mm=xyz[0],Y_mm=xyz[1],
                    Z_mm=xyz[2],Drehung=0,Ebene="Regression",Gewicht_kg=round(u["Gewicht_kg"],2)))
        placed=pd.DataFrame(positions)
        units=pd.DataFrame(records)
        self.assertTrue(app.compute_loading_warnings(placed,decks).empty)
        def state(deck,rows):
            out=app.init_platform_state(deck,80.,40.,100.)
            out.update(placements=rows.to_dict("records"),total_weight=float(rows.Gewicht_kg.sum()))
            return out
        def validate(candidate,old,deck):
            self.assertEqual(int(candidate.Anzahl_Bauteile.sum()),32)
            return (app.find_geometry_conflicts(candidate,decks).empty
                    and app._pinned_manual_support_chain_issues(candidate,decks).empty
                    and app._pinned_manual_physical_conflicts(candidate).empty
                    and app.compute_loading_warnings(candidate,decks).empty
                    and not resultant_issues(candidate,deck))
        new,new_units,report=spread_short_bundle_tops(placed,units,decks,parts,
                build_units=build,make_state=state,can_place=app.can_place_stable,
                commit=app.commit_place,validate=validate,metrics=_metrics)
        self.assertEqual(len(report),1)
        self.assertEqual(report[0]["Kurzteile"],3)
        self.assertEqual(report[0]["Kurzteil_Lagen"],2)
        self.assertEqual(len(new.loc[new.Typ.eq("Bauteil")]),3)
        self.assertEqual(new.Anzahl_Bauteile.sum(),32)
        self.assertEqual(new_units.Anzahl_Bauteile.sum(),32)
        self.assertEqual([p for val in new_units.Bauteile_Liste for p in val.split("|")],
                         parts.Bauteilnummer.tolist())
        self.assertEqual(new.Einheit_ID.nunique(),len(new))
        self.assertTrue(validate(new,placed,deck))
        self.assertLessEqual((new.Z_mm+new.Höhe_mm).max(),2120.)
        for _,r in placed.loc[~placed.Einheit_ID.eq("B0005")].iterrows():
            copy=new.loc[new.Einheit_ID.eq(r.Einheit_ID)].iloc[0]
            self.assertEqual(tuple(copy[["X_mm","Y_mm","Z_mm","Höhe_mm"]]),
                             tuple(r[["X_mm","Y_mm","Z_mm","Höhe_mm"]]))
        short=new.loc[new.Typ.eq("Bauteil")]
        level=short.groupby("Z_mm").size()
        self.assertEqual(int(level.max()),2)
        for _,r in short.iterrows():
            supports=[member_contact_faces(l)[1] for _,l in new.iterrows()
                  if abs(float(r.Z_mm-l.Z_mm-l.Höhe_mm) -
                         (40. if l.Typ=="Bund" else 0.))<.1]
            self.assertGreaterEqual(_coverage(_rect(r),supports),.99999)

    def test_wide_mode_preserves_real_bundles_even_at_ten_percent(self):
        parts, options, platforms, standards = frames(all_options=True)
        placed, summary, used, logs, units = app.create_variant_a_loading_plan(
            parts, options, platforms, standards, allow_beside=True, allow_stack=True,
            allow_rotation=False, use_bundles=True, same_height=True,
            same_attrs=["Höhe_mm"], max_bundle_weight=2500., fuhre_split_attr="PB",
            min_support_width_ratio=.35, prefer_stable_option=True,
            wide_integrated_compare=True, prefer_length_before_stack=True,
            flexible_width_compare=False, enable_area_search=False,
            bundle_order_flex_percent=10.)
        self.assertEqual(len(used), 2)
        self.assertEqual(logs.Bauteile.tolist(), [20,39])
        real = placed.loc[placed.Typ.isin(["Bauteil","Bund"])]
        self.assertEqual(real.Anzahl_Bauteile.sum(), 59)
        self.assertEqual(real.loc[real.Typ.eq("Bund"),"Anzahl_Bauteile"].sum(), 59)
        self.assertTrue(real.Gewicht_kg.le(2500.01).all())
        self.assertNotIn("NICHT VERLADEN", real.Pritsche.tolist())
        for i, (_, deck) in enumerate(used.iterrows()):
            r = real.loc[real.Pritsche.eq(deck.Pritsche)]
            self.assertGreaterEqual((r.Z_mm<=80.1).sum(), 2)
            self.assertLessEqual(_metrics(r,deck)["height"], (1800.,2800.)[i])
            ids = r.sort_values("Logische_Reihenfolge_im_Block",ascending=False).Einheit_ID
            self.assertTrue(_respects_order(r,{str(v):j for j,v in enumerate(ids)}))
        self.assertTrue(app.find_geometry_conflicts(placed,used).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(placed,used).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(placed).empty)
        self.assertTrue(app.compute_loading_warnings(placed,used).empty)


if __name__ == "__main__":
    unittest.main()
