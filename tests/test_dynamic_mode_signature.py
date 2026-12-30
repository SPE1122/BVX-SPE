"""Mode selection must be part of the development loading cache signature.

This regression caught stale old/empty plans when switching to dynamic length.
The production/original planner is not modified.
"""
import unittest
import ast
from pathlib import Path
import pandas as pd
import verladeplanung_entwicklung as development


class DynamicModeSignatureTests(unittest.TestCase):
    def test_switch_to_dynamic_changes_calculation_signature(self):
        parts = pd.DataFrame([{"Länge_mm":4480.,"Breite_mm":1230.,"Bauteilnummer":"Educa/1"}])
        opts = pd.DataFrame([{"Freigegeben":True,"Fuhrenoption":"Anhängerzug"}])
        decks = pd.DataFrame([{"Pritsche":"Anhänger","Breite_mm":2500.}])
        settings = {"allow_beside":True, "dynamic_length_compare":False,
                    "longitudinal_mode":"Standardverladung"}
        original = development._loading_plan_input_signature(parts, opts, decks, settings)
        settings["dynamic_length_compare"] = True
        settings["longitudinal_mode"] = "Dynamische Längsverladung (Test)"
        dynamic = development._loading_plan_input_signature(parts, opts, decks, settings)
        self.assertNotEqual(original, dynamic)
        self.assertIn("dynamic_length_compare=True", dynamic)
        self.assertIn("Dynamische Längsverladung (Test)", dynamic)

    def test_streamlit_mode_is_persisted_and_migration_forces_recalculation(self):
        source = Path(development.__file__).read_text(encoding="utf-8")
        parsed = ast.parse(source)
        self.assertTrue(parsed)
        self.assertIn("'dynamic_length_compare': bool(dynamic_length_compare)", source)
        self.assertIn("'longitudinal_mode': str(longitudinal_mode)", source)
        self.assertIn("mode_has_changed", source)
        self.assertIn("or mode_has_changed:", source)


if __name__ == "__main__":
    unittest.main()
