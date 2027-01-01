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

_DATA = "eNq9mM1u4zYQx18lCNAb4RWH+rB6S9Bku9hsmia72csCgmzTsmqZCigqWWTRN+kxz9BTb36xDkXSsrNhWylADSQa8eM/Q3J+ZibfjnkpinzG39zlUjWTeXN//OPxO7HgX8mN2v41X5PLfMPJad4qXlai3Wy4JFc49t0CH+s3n0SpyJWsl2VFfplxuay2T/MVJ7+2eVWq7ZMinx4ousxOlZDlrVQbkYvskCp5tNuRU8lJ11s/bP1edcVtX7YaLbMPIW/5QzlcqWxfk7dkNuZSTqwtydfpFfhGUUHLNl1xy8VjPfuNrRT5idFlASW/gh0ZBMAkIBdY9pvp3MGEMUCBMJ2EYkZOqKvgGNwElqdYGnzaQ3hiqDUab+bQZ6Y2h2sxohz7tkPTGUO3QaEc+7Yj0xlDtyGjHPu2Y9MZQ7dhoJz7thPTGUO3EaE992lPSG0O1p0Y79WmnpDeGaqdGmwYecezojcHwBFbdhyZ1aNIxaFo2qQ9O6uCkI+Cklk7qw5M6POkIPKnlk/oApQ5QOgJQagmlPkSpQ5SOQJRaRqkPUuogpSMgpZZS6sOUOkypwZTFlH6vnqRpmEQhYVE6SWKWQmo/8b4vSy31YUsdtnT6al+WYurDmDqMafpqX5Zq8FENjmoIXusLLOPgYxwc40Bf7cvdxj7iwREPh8QHEO35giROMIchnEQsObiQLfPgYx4c88BG6VvqwUc9OOohHKVvuQcf9+C4B8P9NLBkBv1Z0EkCU5IkyeRg6y304IMeHPQQD5W2xIOPeHDEQzJU2gIOPsDBAQ7TodKWZ/DxDI5nSIdKW3yZD1/m8GWH+B6mSRzHAGmEculkGjA4SBVmsWU+bJnDltHRPiyuzIcrc7gyGO3D/RHtQ5Y5ZBkb7cNiy3zYMoctC0f7sOgyH7rMocui0T4sw8zHMHMMs3i0DwvzMdnVkPWdKmvhqshzLO8KXvAZF1ghlrU09eB5u8JozFDyueQLLld1hTXfrGyyvKp4k91zWeULnHajZK54UWIByps5sMaUhT4glXoGi3t/6NsORZYF+8/HzV1VZPu/TaXZS4UPzohZDeIkhOx6qpP+dgW/zCQkZN2WZUYu3x51N6a76pcLWu52a16f3m4bIVx4+KueYmPZY2717cKXVp324RKLxbGH/Kv2a441i97VfEZ7i5OMO9OU3ds/8BCfJWLIruvpeim9k2rEtchdNt7XBHu/GPGZYPeLnLj/KwUlTYfH0oTuu7oJvwkuX5Pg0yfTztT/UHsZuUuP/SE61YvKF+r8t7YYlHO13zXJVY1N0tz4buln7ZikeXtMsPGTV7pjMDAMVUE+aCfjcr0vyfU48yM/6HbnCW+cJn1i7Vb6ultcGqFu4f9+rwxfJnNeJndmvTDkxUYJTZhCszXjd5nveX9YExPfQI6I3bp12WiyZok7i4AMFc7TM11ENnbwTxcEz466EL96zyvGk5Ib+JV0gvt9FlkBfRP13LZyiNRqwe90QVmqw1UB3iQ+v8aJHwX5P8c4R6rw+K0Lf811GdehgW8+5Kgz78wXoxWh7YXreljww7/mZ9B8R7//jcqyNQg"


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


def plan(max_bundle_weight,flex_percent):
    parts,options,platforms,standards=exact_diagnostic_frames()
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
