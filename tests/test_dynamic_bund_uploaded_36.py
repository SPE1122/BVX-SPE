"""Regression on BOTH uploaded 2027-01-01 BVX diagnosis archives.

Exact original CSV inputs, not generated part shapes. Prior development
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
from loading_dynamic_bundle_flex import bundle_order_candidates

_DATA = "eNrFmMFu4zYQhl9FMNBTCUckLcnqzekm6WKzu+lmkwCFAUG2aZmwTBkUFS9c9E16zDPsaW9+sQ4pm7LpFIWUQw3EGpHiP0NyPtGTP3uMiyydsIt1KlXZn5bPvV9678WMfUP3avdjukSf0hVDl2mlGM9FtVoxie7g2fczuCwvHgRX6E4Wc56jzxMm5/nuZbpg6PcqzbnavSj0UDKZjJSSfFKphKDb3YvIWLJaoUvJuDLWb7vvC2M8Fnm1YiJZUXTDNny6UMkyQzdX9+iT7N/dorvLscAIo6t3D7+O0NWsmqYXGDUGfHDg+30fYULNZai//T6lBMYN4v5gEKBRnmdsBTMHJTwWxBEkqDHaChItSB1BihqjrSDVggNHcIAao63gQAsGjmCAGqOtYKAFQ0cwRI3RVjDUgpEjGKHGaCsYacGhIzhEjdFWcKgFY0cwRo3RVjDWgth3M9tHR1br3PaN6BkuDS9dgDHEYBcZbJnBHaDBhhrsYoMtN7gDONiQg110sGUHd4AHG3qwiw+2/OAOAGFDEHYRwpYh3AEibCjCLkbYcoRrkGiI8bloFMeDKBggGsT9KKQxifef8NiF4Qq7YGFLFh6+2YUhDbuoYcsajt/swrBHXPaIZY/4b3VBDInEJZFYEgl+s4v6JDs7ypqz7JRLnwRHLkgURpCEZNAPaHRynBkyiUsmsWQS2knWsElcNollkww6yRo6iUsnsXSSms6hvwfJb9YZ9yMyRFEU9U+W1aBJXDSJRZOEbRUNl8TlklguSdRW0WBIXAyJxZAM2yoa6ohLHbHUkbitooGMupBRCxk9hex0w8MwJCQOQCXuD31KTjadGrioCxe1cFHcWdpARV2oqIWKks7S9Q/Fs1+KzU9F2lnawEVduKiFiw46SxvAqAsYtYDRoLO0IY26pFFLGg07SxvkesjWOsVa8UIcqp1rKEMylrEJE1DJ8ELWdct1tZBM1I+iJ85mTC6KHGqTCS+TNM9ZmTwzmaczGHavZKpYxqFQYuUUxkGtIzK4gWppCdZYfJUVg+Lg9sOTVxZ5gcz9Yyp5KhTzRmjcu+LCg+6+98SE8ISufTzjxlunZamQt+Fy5sEUvI0umyST3kHNY3LLqkz1xz3wycs1Z/mGSRBey92PORN7/xiNxMKUX3JbZa/E8EeVzdOFEfN+9uzDyJtDJKWXMQVLoh++geuWCQ/WbPdd8UxBUBJWQkewd0bRqJrnnOnx557uC6gxJSybKNeFVBdfOZtPmIJpikp6sLAbBg/oucJizJsdqh0c7eU6T9W8kCu7m8fbBtupYD9g074wDpd5ATnRtApd2prtB6VXC9OP6bfEFqf65qgqvYKYYEB9f9DUHbu/oRBepCJLngspzNCmacFhCYRu+wCLARm1TZgswdttWjuHPMi1ud3wOnTdYQa8k0zfx36i866aqCbB7Kj0kPV6wJdKTyhdKv5c22LGp0tmu8SiYPXUDuEfpn5ZiVmSVvMEGldprjMdAocdE+ijvpYq0f8eUNtJ/fxPZnH0PkGx30x2v6T/0lvC0BxWD/p1qkD4MpkwnjzWWMHOCogSmiB7pstSr7Ne8ubhe52OGRsLi5UhrE63KDSnEql/QpBhfUYF+yOrvhya4GJeJAP9dZ3mJTvhCDXNcNY1otYXDfZi+s+0fIIsFoXSWQwxe4eQx+KEwP8Ml5yF+7/FevTyaBfxvqVL0I7HNqHbdw9230Ovxq2DPIq77qPdU8Px2SLy3l//AK2Pf/E="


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
        "Holzdichte":450.0,"Max_Bundgewicht":2500.,
        "Standard_Kantholz_erste_Lage":80.,
        "Standard_Einlage_zwischen_Lagen":40.,
        "Standard_Einlage_allgemein":0.,
        "Längenversatz_je_Lage":100.,
    }
    return parts,options,platforms,defaults


def plan(max_bundle_weight,flex_percent):
    parts,options,platforms,standards=exact_diagnostic_frames()
    standards["Max_Bundgewicht"] = float(max_bundle_weight)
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
    def test_lookup_never_splits_bund_and_0_percent_means_strict(self):
        units=pd.DataFrame([
            {"Einheit_ID":"B1","Typ":"Bund","Länge_mm":1500.,"Höhe_mm":600.},
            {"Einheit_ID":"B2","Typ":"Bund","Länge_mm":8000.,"Höhe_mm":360.},
            {"Einheit_ID":"B3","Typ":"Bund","Länge_mm":3611.,"Höhe_mm":720.},
        ])
        self.assertEqual(bundle_order_candidates(units,0),[])
        trial=bundle_order_candidates(units,25.)
        self.assertTrue(trial)
        self.assertTrue(any(x.iloc[0]["Einheit_ID"]=="B2" for x in trial))
        self.assertTrue(all(sorted(x.Einheit_ID)==sorted(units.Einheit_ID)
                            for x in trial))

    def test_1500kg_bund_weight_is_not_reason_to_leave_12_parts_out(self):
        self._check_case(1500.)

    def test_2500kg_bund_weight_is_not_reason_to_leave_12_parts_out(self):
        self._check_case(2500.)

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
        self.assertEqual(baseline_count,36)
        self.assertEqual(selected_count,36)
        expected_parts=exact_diagnostic_frames()[0]["Bauteilnummer"].astype(str).tolist()
        for flex,rows,platforms,log,blocks in ((0,base,decks,logs,units),(25,improved,p2,l2,u2)):
            real=rows[rows["Typ"].isin(["Bund","Bauteil"])]
            if flex == 0:
                # The already fixed strict mode stays exactly as before.
                self.assertEqual(len(platforms),2)
                self.assertEqual(len(log),1 if max_weight==1500. else 2)
            else:
                self.assertEqual(len(platforms),1)
                self.assertEqual(len(log),1)
                self.assertEqual(set(real["Pritsche"]),{"F01 Anhänger"})
            self.assertEqual(sorted(real["Einheit_ID"]),sorted(blocks["Einheit_ID"]))
            actual=[part for value in blocks["Bauteile_Liste"] for part in value.split("|")]
            self.assertEqual(actual,expected_parts)  # strict, complete source sequence
            self.assertTrue((real["Gewicht_kg"] <= max_weight + .01).all())
            self.assertTrue((blocks["Gewicht_kg"] <= max_weight + .01).all())
            self.assertAlmostEqual(float(real["Gewicht_kg"].sum()),
                                   float(exact_diagnostic_frames()[0]["Gewicht_kg"].sum()),places=0)
            self.assertTrue(app.find_geometry_conflicts(rows,platforms).empty)
            self.assertTrue(app._pinned_manual_support_chain_issues(rows,platforms).empty)
            self.assertTrue(app._pinned_manual_physical_conflicts(rows).empty)
            for pname, group in real.groupby("Pritsche"):
                ranks={str(r["Einheit_ID"]):-int(r["Logische_Reihenfolge_im_Block"])
                       for _,r in blocks[blocks["Pritschenblock"].eq(pname)].iterrows()}
                self.assertTrue(_respects_order(group,ranks))
            if flex == 0:
                continue
            self.assertTrue(app.compute_loading_warnings(rows,platforms).empty)
            # Do not rely on the footprint of a long mixed-dimension bundle
            # as a virtual full top bearing surface.
            for _,row in blocks[blocks["Typ"].eq("Bund")].iterrows():
                for col,dim in (("Einzellängen_mm","Länge_mm"),("Einzelbreiten_mm","Breite_mm")):
                    sizes=[float(v) for v in row[col].split("|")]
                    self.assertEqual(len(sizes),int(row["Anzahl_Bauteile"]))
                    self.assertTrue(all(abs(v-float(row[dim]))<=.1 for v in sizes))
            height=float((real["Z_mm"]+real["Höhe_mm"]).max())
            self.assertLessEqual(height,1920.1 if max_weight==1500. else 2100.1)
            print("BUND SAFE",max_weight,"units",len(real),"decks",len(platforms),"height",height)



if __name__=="__main__":
    unittest.main()
