import unittest
import pandas as pd
from bundle_contact_check import centered_bundle_contact_issues
from pdf_bundle_display import member_contact_faces, expand_bundle_display_rows

def rect_area(rectangles):
    # These fixtures have only one supporting rectangle.
    return sum((x1-x0)*(y1-y0) for x0,x1,y0,y1 in rectangles)

def unit():
    return pd.Series(dict(Pritsche="F01",Typ="Bund",Einheit_ID="B001",
        Anzahl_Bauteile=2,Bauteile_Liste="A|B",Ansicht_Liste="P1|P2",
        Einzellängen_mm="3000|1500",Einzelbreiten_mm="1200|1000",
        Einzelhöhen_mm="180|180",Einlage_allgemein_mm=0.,
        Länge_mm=3000.,Breite_mm=1200.,Höhe_mm=360.,
        X_mm=0.,Y_mm=0.,Z_mm=80.,Drehung=0))
def deck(length):
    return pd.DataFrame([dict(Pritsche="F01",Länge_mm=length,
        Breite_mm=2500.,Überhang_hinten_mm=0.,Kantholz_erste_Lage_mm=80.,
        **{"Mindest_Stützbreite_%":35.})])

class ContactTest(unittest.TestCase):
    def test_actual_face_matches_rendered_position(self):
        row=unit()
        bottom,top,centered=member_contact_faces(row)
        self.assertTrue(centered)
        self.assertEqual(bottom,(750.,2250.,100.,1100.))
        expanded=expand_bundle_display_rows(pd.DataFrame([row]),center_bottom=True)
        self.assertEqual(expanded.iloc[0]["X_mm"],750.)
        self.assertEqual(expanded.iloc[0]["Y_mm"],100.)
        # Old production drawing is unaffected unless centering is enabled.
        old=expand_bundle_display_rows(pd.DataFrame([row]))
        self.assertEqual(old.iloc[0]["X_mm"],0.)
    def test_lost_support_is_detected(self):
        result=centered_bundle_contact_issues(pd.DataFrame([unit()]),deck(1050.),rect_area)
        self.assertEqual(len(result),1)
        self.assertIn("20.0%",result.iloc[0]["Details"])
    def test_full_support_passes(self):
        result=centered_bundle_contact_issues(pd.DataFrame([unit()]),deck(3000.),rect_area)
        self.assertTrue(result.empty)

    def test_all_members_of_affected_bundle_share_common_center(self):
        row=unit()
        row["Anzahl_Bauteile"]=3
        row["Einzellängen_mm"]="1800|3000|1500"
        row["Einzelbreiten_mm"]="1100|1200|1000"
        row["Einzelhöhen_mm"]="180|180|180"
        row["Bauteile_Liste"]="A|B|C"
        row["Ansicht_Liste"]="P1|P2|P3"
        row["Höhe_mm"]=540.
        expanded=expand_bundle_display_rows(pd.DataFrame([row]), center_bottom=True)
        self.assertEqual(list(expanded.X_mm+expanded.Länge_mm/2),[1500.]*3)
        self.assertEqual(list(expanded.Y_mm+expanded.Breite_mm/2),[600.]*3)
        bottom,top,centered=member_contact_faces(row)
        self.assertTrue(centered)
        self.assertEqual(top,(600.,2400.,50.,1150.))
        self.assertEqual(bottom,(750.,2250.,100.,1100.))

    def test_internal_interfaces_can_be_reported(self):
        row=unit()
        row["Einzellängen_mm"]="3000|600"
        warnings=centered_bundle_contact_issues(pd.DataFrame([row]),deck(3000.),rect_area,include_internal=True)
        self.assertEqual(list(warnings.Typ),["Bundauflage intern"])
