"""Historischer Fehler: automatisch erzeugtes Unterbauholz durchdringt 6 Bauteile.

Die X/Y/Z-Daten sind aus der Verladediagnose vom 29.12.2026,
ohne Kundennamen oder Bauteilkennzeichnungen uebernommen.
Dieser Test prueft die echte physische Geometriekontrolle;
die optimierte Neuplanung kann trotzdem andere Koordinaten waehlen.
"""
import unittest
import pandas as pd

import bvx_auswertung_streamlit as app


class DiagnosticCollisionRegression(unittest.TestCase):
    def test_support_cannot_pass_through_six_load_units(self):
        rows = []
        for level, z in enumerate((80., 260., 440., 620., 800., 980.)):
            rows.append({
                'Fuhre_Nr': 1, 'Pritsche': 'F01 Anhaenger',
                'Typ': 'Bauteil', 'Einheit_ID': f'REF_E{level}',
                'X_mm': 4573.9, 'Y_mm': 20., 'Z_mm': z,
                'Länge_mm': 3611., 'Breite_mm': 1230., 'Höhe_mm': 180.,
            })
        rows.append({
            'Fuhre_Nr': 1, 'Pritsche': 'F01 Anhaenger',
            'Typ': 'Unterbau', 'Einheit_ID': 'REF_SUPPORT',
            'X_mm': 7672.2, 'Y_mm': 20., 'Z_mm': 80.,
            'Länge_mm': 630.4, 'Breite_mm': 1230., 'Höhe_mm': 1260.,
        })
        issues = app._pinned_manual_physical_conflicts(pd.DataFrame(rows))
        self.assertEqual(len(issues), 6, issues.to_string(index=False))


    def test_placement_refuses_existing_underbau_penetration(self):
        from test_flexible_loading_integration import make_platform
        deck = make_platform(width=2500).iloc[0].copy()
        deck['Pritsche'] = 'F01 Anhaenger'
        deck['Überhang_hinten_mm'] = 2000.
        state = app.init_platform_state(deck, 80., 40., 0.)
        state['placements'].append({
            'Typ': 'Unterbau', 'Einheit_ID': 'UBP_E0005_1',
            'X_mm': 7672.2, 'Y_mm': 20., 'Z_mm': 80.,
            'Länge_mm': 630.4, 'Breite_mm': 1230., 'Höhe_mm': 1260.,
        })
        self.assertFalse(app.can_place(
            state, 4573.9, 20., 80., 3611., 1230., 180., 359.8
        ))
        self.assertTrue(app._collides_with_existing_physical_support(
            state, 4573.9, 20., 80., 3611., 1230., 180.
        ))
        # A neighbouring lane must remain placeable.
        self.assertFalse(app._collides_with_existing_physical_support(
            state, 4573.9, 1250., 80., 3611., 1230., 180.
        ))


if __name__ == '__main__':
    unittest.main()
