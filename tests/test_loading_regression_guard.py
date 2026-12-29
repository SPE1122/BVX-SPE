"""Schnelle Selbsttests fuer das Regressions-Freigabegate."""
import unittest
from loading_regression import compare_reports


def sample(**changes):
    row = {
        'case': 'ref', 'mode': 'two_lane', 'source_units': 4,
        'loaded_units': 4, 'identity_ok': True, 'unloaded_units': 0,
        'fuhren': 1, 'pritschen': 1,
        'geometry_conflicts': 0, 'support_conflicts': 0, 'physical_conflicts': 0,
    }
    row.update(changes)
    return {'schema': 1, 'cases': [row]}


class RegressionGuardTests(unittest.TestCase):
    def test_equal_case_passes(self):
        self.assertEqual(compare_reports(sample(), sample()), [])

    def test_more_platforms_is_rejected(self):
        self.assertTrue(compare_reports(sample(), sample(pritschen=2)))

    def test_more_trips_is_rejected(self):
        self.assertTrue(compare_reports(sample(), sample(fuhren=2)))

    def test_new_physical_collision_is_rejected(self):
        self.assertTrue(compare_reports(sample(), sample(physical_conflicts=1)))

    def test_preexisting_collision_must_be_fixed(self):
        self.assertTrue(compare_reports(sample(physical_conflicts=6),
                                        sample(physical_conflicts=6)))

    def test_missing_unit_is_rejected(self):
        self.assertTrue(compare_reports(sample(), sample(loaded_units=3)))

    def test_improved_trip_count_passes(self):
        self.assertFalse(compare_reports(sample(fuhren=2, pritschen=2),
                                         sample(fuhren=1, pritschen=1)))


if __name__ == '__main__':
    unittest.main()
