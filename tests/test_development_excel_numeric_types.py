"""Regression: Pandas 3 rejects fractional values assigned to integer columns.

The Bauteile Excel path is used by the development loading planner.
"""
import io
import unittest

import pandas as pd
import verladeplanung_entwicklung as development


class ExcelNumericTypeTests(unittest.TestCase):
    def test_zero_integer_volume_and_weight_are_filled_with_fractional_values(self):
        source = pd.DataFrame([
            {"Bauteilnummer": "X01", "Länge_mm": 1200, "Breite_mm": 1000,
             "Höhe_mm": 140, "Volumen_m3": 0, "Gewicht_kg": 0},
            {"Bauteilnummer": "X02", "Länge_mm": 4480, "Breite_mm": 1230,
             "Höhe_mm": 180, "Volumen_m3": 0, "Gewicht_kg": 0},
        ])
        stream = io.BytesIO()
        with pd.ExcelWriter(stream, engine="openpyxl") as writer:
            source.to_excel(writer, sheet_name="Bauteile", index=False)
        stream.seek(0)
        result, messages = development.read_parts_excel_to_dataframe(stream, density_kg_m3=500)
        self.assertEqual(len(result), 2)
        self.assertEqual(result["Volumen_m3"].dtype.kind, "f")
        self.assertEqual(result["Gewicht_kg"].dtype.kind, "f")
        self.assertAlmostEqual(float(result.iloc[0]["Volumen_m3"]), 0.168)
        self.assertAlmostEqual(float(result.iloc[0]["Gewicht_kg"]), 84)
        self.assertAlmostEqual(float(result.iloc[1]["Volumen_m3"]), 0.991872)
        self.assertAlmostEqual(float(result.iloc[1]["Gewicht_kg"]), 495.936)

    def test_existing_float_volume_is_preserved_and_only_missing_weight_filled(self):
        source = pd.DataFrame([
            {"Bauteilnummer": "Y01", "Länge_mm": 1000, "Breite_mm": 1200,
             "Höhe_mm": 140, "Volumen_m3": 0.175, "Gewicht_kg": 0}
        ])
        stream = io.BytesIO()
        with pd.ExcelWriter(stream, engine="openpyxl") as writer:
            source.to_excel(writer, sheet_name="Bauteile", index=False)
        stream.seek(0)
        result, _ = development.read_parts_excel_to_dataframe(stream, density_kg_m3=500)
        self.assertAlmostEqual(float(result.iloc[0]["Volumen_m3"]), 0.175)
        self.assertAlmostEqual(float(result.iloc[0]["Gewicht_kg"]), 87.5)


if __name__ == "__main__":
    unittest.main()
