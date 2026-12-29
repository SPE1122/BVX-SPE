"""Tests: longitudinal use of front and rear in both side lanes."""
import unittest
import pandas as pd
from verlade_varianten_flex import laengspaare_je_seite


class FourZoneScoringTests(unittest.TestCase):
    def setUp(self):
        self.deck = pd.Series({'Pritsche': 'P1', 'Länge_mm': 7600., 'Breite_mm': 2500.})
        self.base = {
            'Pritsche': 'P1', 'Typ': 'Bauteil', 'Z_mm': 80.,
            'Höhe_mm': 180., 'Breite_mm': 1230.,
        }

    def part(self, x, y, length=3000.):
        return {**self.base, 'X_mm': x, 'Y_mm': y, 'Länge_mm': length}

    def test_four_zone_pairs_are_counted(self):
        df = pd.DataFrame([
            self.part(0, 10), self.part(3500, 10),
            self.part(0, 1260), self.part(3500, 1260),
        ])
        self.assertEqual(laengspaare_je_seite(df, self.deck), 2)

    def test_two_towers_are_not_pairs(self):
        df = pd.DataFrame([
            self.part(0, 10), self.part(0, 10),
            self.part(0, 1260), self.part(0, 1260),
        ])
        self.assertEqual(laengspaare_je_seite(df, self.deck), 0)

    def test_long_bridge_is_not_mistaken_for_pair(self):
        df = pd.DataFrame([
            self.part(0, 10), self.part(3600, 10, 8100),
            self.part(0, 1260), self.part(3600, 1260, 8100),
        ])
        self.assertEqual(laengspaare_je_seite(df, self.deck), 0)

    def test_only_one_side_does_not_count_as_both(self):
        df = pd.DataFrame([
            self.part(0, 10), self.part(3500, 10),
            self.part(0, 1260), self.part(0, 1260),
        ])
        self.assertEqual(laengspaare_je_seite(df, self.deck), 1)


if __name__ == '__main__':
    unittest.main()
