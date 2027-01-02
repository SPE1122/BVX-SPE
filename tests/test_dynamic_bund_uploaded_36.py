"""Regression on BOTH uploaded 2027-01-01 BVX diagnosis archives.

Anonymisierte Eingabe-CSV mit unveränderten Geometrie-/Gewichtswerten. Prior development
branch loaded only 24/36 when bundling was active, regardless of max Bund
weight 1500kg or 2500kg. Compare strict 0% and optional 25% with physical,
geometry, and bearing validators; never split bundles invisibly.
"""
import base64
import io
import json
import unittest
import zlib

import pandas as pd
import verladeplanung_entwicklung as app
from loading_shelf_search import _respects_order

_DATA = "eNq9mM1u4zYQx19lEaA3wisO9dlbgibbxWZTNtlNLgEE2aZl1TIVUFSySNE36THP0FNvfrGOPulkQ7R0gBpwJHGG/xl+/EZmfj8ShcyzuXh/lyldzxb1/dGPRx/lUnwjV3r392JDLrKtICdZo0VRyma7FYpw9P24xMvm/VdZaMJVtSpK8stcqFW5e1qsBfm1ycpC7540+VoLlR5rrYp5o1Mg57snmYt0uyUnShS6u/t599e6u7muymYrZLpl5IN4KBZrnW5y8uH0ilyoGT8n/ORWUkLJpVgJJeRjNf9NbDT5grmlHiUcvzdC6ZSS9kMDz5t5hALrLnH715sxBijhJzPfD0bvsdutBJs6oDr0buCoDpM6s6kzVGe9G3NUZ5O6b1P3Ud3v3XxHdX9SD2zqAaoP/oGjejCphzb1ENXD3i10VA8n9cimHqF61LtFjurRpB7b1GNUj3u32FE9ntQTm3qC6knvljiqJ5M69SzyaOD47f08V548E8DGKxo4HcFzBtYQS23IooHTkT1XZqmBltqoRQOnI36u2FLDLbWBiwZORwJdyaUGXWpjFw2cjj1c4aWGXmrDFw2cjhy68ksNwNRGMBo4HVHsEWYhpd8HiJLEjwKfsCCZRSFLIBk+4RTOEE1tSKOB05HN+G3hDOLUxjgaOB1hTd4WzjAPNubRwGFAF7w3hQNTAcBWAdDAYQAZ6NvC7b3BbfUADRzGV/jzeuBBsBcOojBCYsCfBSwyb3FTEcBWEdDAYQAbmHsIUxPAVhPQwGFAG3z3EKYqgK0qoIHD0AP6qhB7A7SeWRc6iyAmURTNzDKYkgC2koAGDkMPCJ3UTT0AWz1AA4cBZIic1A3+YMMfDRwGbiF2Uje0g412NHAYMIXESd3AzWxwo4GzgUr2HO7nGycMQ4AkQNFkFnsMzOZhBmpmgxoNnA00MnpYGAMzs8GMBs4GIhkcFmbvd7kNaDRwNv4wZ4eFMVAzG9Ro4Gwgk/mHhTFgMxvYaOBs6MGCw8IYwpmNcDRwNuxNFh4WxqB+RKZDanWni0qOx9QzPD/mIhdzIfEIWlSqP3CeNWtMqHclN4VYCrWuSjxUzos6zcpS1Om9UGW2xG5XWmVa5AWecEW9wH54SJU5PuAxd4N3t/KLagQe4M4/3byrq7Ii3fN1popMavHumJDBhZJjue6Otuqxya1ujBw3q7LArNVrPntjvSszvarUdhrt/rBwuBrzxUFdigIvq6rMhWmV7Zm9mx5UevXE/Tn7lk6n7vZh77h9irOKHfrnUbM17P7EE/46k3l6XynZdTVN6wJHIdu2TzgenPHHVKgao51nffDTQpbt7eND0afeGroOPynRPide2q5LM9dmAaZeuHA5NhZdh8umHVC20cV9fy+XxWIjJpNcV6If2pj+OPSTRi7TrFml2LjNynYnYOK4RST53F5rnbb/99CP897/h25yVvggVGoGO0ypxVpj1xJnD+3tamP6Kp2LIr3utx2urMQssQk3wGJTt/PcTrlxxm3ZrsCtnLZdtwP7HROF3bsA+pc+xP2bIRheFP1lbMJLh5rf/jnLyloQYm7xrWKEJn0WDALtt2u5aNQ7WemHdppz3KlDmrfy2Zb/1xThuxT/1/z2CHXLcmj5r4m+iOKS7lQa6Msy8WqubWJ7ufY25rbsL+I4ZHv0xz/gteD/"


def exact_diagnostic_frames():
    raw=json.loads(zlib.decompress(base64.b64decode(_DATA)).decode())
    parts=pd.read_csv(io.StringIO(raw["eingabe/parts.csv"]),
                      keep_default_na=False)
    options=pd.read_csv(io.StringIO(raw["eingabe/options.csv"]),
                        keep_default_na=False)
    platforms=pd.read_csv(io.StringIO(raw["eingabe/platforms.csv"]),
                          keep_default_na=False)
    for df in (options,platforms):
        for col in ("Freigegeben","Wiederholen_bis_alles_verladen",
                    "Freigabe","Drehen_90_erlaubt","Runge_aktiv",
                    "Breite_Bund_auf_schmal_verhindern",
                    "Auflager_bei_Verladeplanung_beruecksichtigen"):
            if col in df.columns:
                df[col]=df[col].astype(str).str.lower().eq("true")
    defaults={
        "Holzdichte":500.0,"Max_Bundgewicht":2500.,
        "Standard_Kantholz_erste_Lage":80.,
        "Standard_Einlage_zwischen_Lagen":40.,
        "Standard_Einlage_allgemein":0.,
        "Längenversatz_je_Lage":100.,
    }
    return parts,options,platforms,defaults


def plan(max_bundle_weight,flex_percent,density=500.,long_mix=False):
    parts,options,platforms,standards=exact_diagnostic_frames()
    if long_mix:
        # Anonymized dimensional regression: 36 elements, the same order
        # and numeric dimensions as the raised 2.68m mixed-load case.
        sizes = ([(4480,1230)]*3 + [(1731,1230),(1801,1230)] +
                 [(4480,1230)]*2 + [(3611,1230)]*14 +
                 [(3611,1025)]*3 + [(8000,1200)]*5 + [(3611,1025)]*7)
        parts["Länge_mm"]=[x for x,_ in sizes]
        parts["Breite_mm"]=[y for _,y in sizes]
        parts["Höhe_mm"]=180.
        parts["Volumen_m3"]=parts["Länge_mm"]*parts["Breite_mm"]*parts["Höhe_mm"]/1e9
        parts["Gewicht_kg"]=parts["Volumen_m3"]*500.
    if density != 500.:
        parts["Gewicht_kg"] = (pd.to_numeric(parts["Gewicht_kg"])*density/500.)
        if not long_mix:
            parts["Gewicht_kg"]=parts["Gewicht_kg"].round(2)
        if "Holzdichte" in parts:
            parts["Holzdichte"]=density
        standards["Holzdichte"]=density
    return app.create_variant_a_loading_plan(
        parts,options,platforms,standards,
        allow_beside=True,allow_stack=True,allow_rotation=False,
        center_geometric=True,max_fuhren=50,
        use_bundles=True,max_bundle_weight=max_bundle_weight,
        bundle_spacer_height=40.,general_spacer_height=0.,
        same_height=False,same_width=False,
        same_quality=False,same_profile=False,
        label_attr="Bauteilnummer",same_attrs=[],
        bundle_order_flex_percent=flex_percent,
        prevent_wide_on_narrow=True,min_support_width_ratio=.35,
        max_unsupported_length_percent=0.,
        max_unsupported_side_percent=0.,
        fuhre_split_attr="Aus",fill_remainder_next_group=False,
        prefer_stable_option=True,dynamic_length_compare=True,
        enable_area_search=False,prefer_support_quality=True,
        enable_multilayer_compaction=False,
        avoid_unnecessary_overhang=False,
    )


class BundDiagnosticsRegression(unittest.TestCase):
    def test_order_check_rejects_missing_or_invalid_placement(self):
        good = dict(Einheit_ID="B001", Pritsche="F01", X_mm=0., Y_mm=0.,
                    Z_mm=80., Länge_mm=3000., Breite_mm=1200., Höhe_mm=180.)
        ranks = {"B001": 0, "B002": 1}
        upper = dict(good, Einheit_ID="B002", Z_mm=260.)
        self.assertTrue(_respects_order(pd.DataFrame([good, upper]), ranks))
        self.assertFalse(_respects_order(pd.DataFrame([good, upper]), {"B001": 1, "B002": 0}))
        for invalid in (
            dict(upper, Pritsche="NICHT VERLADEN", X_mm=None, Y_mm=None, Z_mm=None),
            dict(upper, Z_mm=None),
            dict(upper, Z_mm=float("nan")),
            dict(upper, Z_mm=pd.NA),
            dict(upper, X_mm=float("inf")),
            dict(upper, Höhe_mm=0.),
            dict(upper, Pritsche="NICHT VERLADEN"),
            dict(upper, Einheit_ID="UNKNOWN"),
        ):
            # Both isolated and mixed placed/unplaced rows must be rejected,
            # regardless of whether pandas represents missing data as None/NaN.
            with self.subTest(invalid=invalid):
                self.assertFalse(_respects_order(pd.DataFrame([invalid], dtype=object), ranks))
                self.assertFalse(_respects_order(pd.DataFrame([good, invalid]), ranks))

    def test_1500kg_bund_weight_is_not_reason_to_leave_12_parts_out(self):
        self._check_case(1500.)

    def test_2500kg_bund_weight_is_not_reason_to_leave_12_parts_out(self):
        self._check_case(2500.)

    def test_spread_long_mixed_bundles_preserves_all_parts(self):
        rows,summary,decks,trips,units=plan(2500.,0.,450.,long_mix=True)
        real=rows[rows["Typ"].isin(["Bund","Bauteil"])]
        self.assertEqual(len(decks),1)
        self.assertEqual(int(real["Anzahl_Bauteile"].sum()),36)
        self.assertEqual(len(trips),1)
        self.assertLessEqual(float((real["Z_mm"]+real["Höhe_mm"]).max()),2180.1)
        self.assertLessEqual(abs(float(summary.iloc[0]["Schwerpunkt_Abstand_X_mm"])),100.)
        self.assertLessEqual(abs(float(summary.iloc[0]["Schwerpunkt_Y_mm"])-1250.),50.)
        small=real[real["Länge_mm"]<2000.].sort_values("X_mm")
        self.assertEqual(len(small),2)
        self.assertLessEqual(abs(float(small.iloc[0]["Z_mm"]-small.iloc[1]["Z_mm"])),.1)
        self.assertLessEqual(float(small.iloc[0]["X_mm"]+small.iloc[0]["Länge_mm"]),float(small.iloc[1]["X_mm"])+.1)
        self.assertTrue(app.find_geometry_conflicts(rows,decks).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(rows,decks).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(rows).empty)
        self.assertTrue(app.compute_loading_warnings(rows,decks).empty)
        self.assertTrue((units["Gewicht_kg"]<=2500.01).all())
        order=[v for x in units["Bauteile_Liste"] for v in x.split("|")]
        self.assertEqual(order,exact_diagnostic_frames()[0]["Bauteilnummer"].astype(str).tolist())
        self.assertTrue(_respects_order(real,{str(r["Einheit_ID"]):-int(r["Logische_Reihenfolge_im_Block"]) for _,r in units.iterrows()}))

    def test_spread_long_mixed_bundles_at_500kg_density(self):
        # Same geometry as the later online report, but 500 rather than
        # 450 kg/m³. The raised 2.68 m result must not be retained.
        rows,summary,decks,trips,units=plan(2500.,0.,500.,long_mix=True)
        real=rows[rows["Typ"].isin(["Bund","Bauteil"])]
        self.assertEqual(len(decks),1)
        self.assertEqual(len(trips),1)
        self.assertEqual(int(real["Anzahl_Bauteile"].sum()),36)
        self.assertLessEqual(float((real["Z_mm"]+real["Höhe_mm"]).max()),2320.1)
        self.assertLessEqual(abs(float(summary.iloc[0]["Schwerpunkt_Abstand_X_mm"])),100.)
        self.assertLessEqual(abs(float(summary.iloc[0]["Schwerpunkt_Y_mm"])-1250.),50.)
        self.assertTrue(units["Bundbildung"].str.contains("Bundflächen längs verteilt",regex=False).all())
        self.assertTrue((units["Gewicht_kg"]<=2500.01).all())
        small=real[real["Länge_mm"]<2000.].sort_values("X_mm")
        self.assertEqual(len(small),2)
        self.assertLessEqual(abs(float(small.iloc[0]["Z_mm"]-small.iloc[1]["Z_mm"])),.1)
        self.assertLessEqual(float(small.iloc[0]["X_mm"]+small.iloc[0]["Länge_mm"]),float(small.iloc[1]["X_mm"])+.1)
        self.assertTrue(app.find_geometry_conflicts(rows,decks).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(rows,decks).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(rows).empty)
        self.assertTrue(app.compute_loading_warnings(rows,decks).empty)
        self.assertTrue(_respects_order(real,{str(r["Einheit_ID"]):-int(r["Logische_Reihenfolge_im_Block"]) for _,r in units.iterrows()}))
        order=[v for x in units["Bauteile_Liste"] for v in x.split("|")]
        self.assertEqual(order,exact_diagnostic_frames()[0]["Bauteilnummer"].astype(str).tolist())
        diag=rows.attrs.get("loading_diagnostics",{}).get("counts",{})
        self.assertGreater(diag.get("Bundflächen: Zusatzsuche aktiv",0),0)
        self.assertGreater(diag.get("Bundflächen: sicherere Anordnung übernommen",0),0)

    def test_450kg_density_no_towers_even_at_zero_percent(self):
        for flex in (0., 5., 10.):
            with self.subTest(flex=flex):
                rows, summary, decks, trips, units = plan(2500., flex, 450.)
                real=rows[rows["Typ"].isin(["Bund","Bauteil"])]
                self.assertEqual(len(decks),1)
                self.assertEqual(len(trips),1)
                self.assertEqual(int(real["Anzahl_Bauteile"].sum()),36)
                self.assertLessEqual(float((real["Z_mm"]+real["Höhe_mm"]).max()),1920.1)
                self.assertTrue(app.find_geometry_conflicts(rows,decks).empty)
                self.assertTrue(app._pinned_manual_support_chain_issues(rows,decks).empty)
                self.assertTrue(app._pinned_manual_physical_conflicts(rows).empty)
                self.assertTrue(app.compute_loading_warnings(rows,decks).empty)
                self.assertTrue((units["Gewicht_kg"] <= 2500.01).all())
                ordered=[v for x in units["Bauteile_Liste"] for v in x.split("|")]
                self.assertEqual(ordered,exact_diagnostic_frames()[0]["Bauteilnummer"].astype(str).tolist())

    def _check_case(self,max_weight):
        base,summary,decks,logs,units=plan(max_weight,0.)
        improved,s2,p2,l2,u2=plan(max_weight,25.)
        def count_loaded(df):
            real=df[df["Typ"].astype(str).isin(["Bund","Bauteil"])]
            actual=real[real["Pritsche"].astype(str)!="NICHT VERLADEN"]
            return int(actual["Anzahl_Bauteile"].sum())
        baseline_count=count_loaded(base)
        selected_count=count_loaded(improved)
        print("BUND DIAG",max_weight,"strict",baseline_count,
              "flex25",selected_count,"fuhren",len(logs),len(l2))
        self.assertEqual(int(units["Anzahl_Bauteile"].sum()),36)
        self.assertEqual(int(u2["Anzahl_Bauteile"].sum()),36)
        self.assertGreater(baseline_count,24,"8m bearer remains unplaceable")
        self.assertGreaterEqual(selected_count,baseline_count,
                                "Optional flex must not lose pieces")
        # The user's 2500kg maximum is a CAP, not a command to create
        # 9-piece high bundles. Optional search must be able to choose
        # smaller safe bundles and attain the same single trip as 1500kg.
        self.assertEqual(len(l2),1,"User's optional Bundoptimierung needs one Fuhre")
        if max_weight>=2500.:
            self.assertTrue(
                u2["Bundbildung"].astype(str)
                    .str.contains("Bundlimit optimiert").any(),
                "Must show which smaller bundle cap was chosen",
            )
        self.assertTrue(all(
            float(weight)<=float(max_weight)+.01
            for weight in u2["Gewicht_kg"]
        ))
        self.assertTrue(app.find_geometry_conflicts(base,decks).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(base,decks).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(base).empty)
        self.assertTrue(app.find_geometry_conflicts(improved,p2).empty)
        self.assertTrue(app._pinned_manual_support_chain_issues(improved,p2).empty)
        self.assertTrue(app._pinned_manual_physical_conflicts(improved).empty)


if __name__=="__main__":
    unittest.main()
