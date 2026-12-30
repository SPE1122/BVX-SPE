"""The original two-lane option must never invoke the new four-zone planner."""
import unittest
from unittest.mock import patch
import pandas as pd
from verlade_varianten_flex import calculate_flexible_loading


class FourZoneModeIsolation(unittest.TestCase):
    def _call(self, four_zone):
        rows = pd.DataFrame([
            dict(Einheit_ID=f'R{i}', Typ='Bauteil', Anzahl_Bauteile=1,
                 Länge_mm=3000., Breite_mm=1200., Höhe_mm=150.,
                 Gewicht_kg=100.) for i in range(10)
        ])
        deck = pd.Series({
            'Pritsche':'P', 'Länge_mm':7600., 'Breite_mm':2500.,
            'Max_Höhe_mm':2800., 'Max_Gewicht_kg':20000.,
            'Eigengewicht_Pritsche_kg':1000.,
            'Überhang_hinten_mm':0., 'Überhang_vorne_mm':0.,
            'Kantholz_erste_Lage_mm':80.,
            'Einlage_zwischen_Lagen_mm':0., 'Einlage_allgemein_mm':0.,
        })
        def init(*args):
            return dict(placements=[], Pritsche='P')
        def commit(state, unit, x, y, z, length, width, height, rotation, mode):
            state['placements'].append(dict(
                Einheit_ID=unit['Einheit_ID'], Typ='Bauteil', Pritsche='P',
                X_mm=x, Y_mm=y, Z_mm=z, Länge_mm=length,
                Breite_mm=width, Höhe_mm=height, Gewicht_kg=100.,
            ))
        return calculate_flexible_loading(
            rows, deck, two_lane=True, flexible_width=False,
            four_zone_compare=four_zone,
            init_platform_state=init, can_place_stable=lambda *a: True,
            commit_place=commit,
            find_geometry_conflicts=lambda *a: pd.DataFrame(),
            support_chain_issues=lambda *a: pd.DataFrame(),
            physical_conflicts=lambda *a: pd.DataFrame(),
            recompute_summary=lambda *a: pd.DataFrame(),
            load_quality=lambda *a: {'score':1000.},
            base_default=80., layer_default=0., general_default=0.,
            gap_default=100., prevent_wide_on_narrow=True,
            min_support_ratio=.35, max_unsupported_length_mm=0.,
            max_unsupported_side_mm=0., max_unsupported_length_percent=0.,
            max_unsupported_side_percent=0., prefer_support_quality=True,
        )

    def test_original_two_lane_never_calls_any_four_zone_search(self):
        with patch('loading_area_search.pack_area_units',
                   side_effect=AssertionError('area search called')) as area:
            with patch('loading_four_zone_seed.try_four_zone_short_base',
                       side_effect=AssertionError('new search called')) as seeded:
                self._call(False)
                area.assert_not_called()
                seeded.assert_not_called()

    def test_new_option_does_call_its_separate_search(self):
        with patch('loading_four_zone_seed.try_four_zone_short_base',
                   return_value=(pd.DataFrame(), 'test')) as seeded:
            self._call(True)
            self.assertGreater(seeded.call_count, 0)


if __name__ == '__main__':
    unittest.main()
