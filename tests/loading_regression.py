"""Reproduzierbare BVX-Verladetests (anonymisierte Referenzgeometrien).

Aufruf:
    python -m tests.loading_regression --output report.json
    python -m tests.loading_regression --compare base.json new.json

Die Vergleichsgrenzen sind absichtlich konservativ. Bestehende physische
Konflikte werden als Sicherheitsproblem ausgewiesen und nie freigegeben.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "loading_regression_cases.json"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HELPERS = {"Unterbau", "Kantholz", "Bundeinlage", "Einlage", "Lagenholz"}


def make_inputs(case):
    parts = []
    for i, (length, width, height, weight, rank, qty) in enumerate(case["rows"], 1):
        uid = f"REF_{i:03d}"
        # Die Bezeichnung wird nur fuer Tests verwendet; keine Kundendaten.
        parts.append({
            "Index": i, "Stück": int(qty), "Name": "Referenz",
            "Bauteilnummer": uid, "PartId": uid, "Pak": uid,
            "Pak/Unit": uid, "GES": "Test", "PB": "PB1", "Nr.PL": int(rank),
            "Profil": "", "Oberfläche": "", "Qualität": "",
            "User_Attribut_2": "", "Länge_mm": float(length),
            "Breite_mm": float(width), "Höhe_mm": float(height),
            "Gewicht_kg": float(weight),
            "Volumen_m3": float(length * width * height) / 1e9,
            "Fläche_m2": float(length * width) / 1e6,
        })
    parts_df = pd.DataFrame(parts)
    width = float(case["deck_width_mm"])
    options = pd.DataFrame([
        {"Freigegeben": True, "Priorität": 1, "Fuhrenoption": "Anhaengerzug",
         "Wiederholen_bis_alles_verladen": True, "Strategie": "Variante A"},
        {"Freigegeben": True, "Priorität": 2, "Fuhrenoption": "LKW solo",
         "Wiederholen_bis_alles_verladen": True, "Strategie": "Variante A"},
        {"Freigegeben": True, "Priorität": 3, "Fuhrenoption": "Auflieger",
         "Wiederholen_bis_alles_verladen": True, "Strategie": "Variante A"},
    ])
    platforms = []
    for option, name, order, mass, rear, front, weight in [
        ("Anhaengerzug", "LKW", 1, 12000., 0., 0., 1000.),
        ("Anhaengerzug", "Anhaenger", 2, 12000., 2000., 0., 1000.),
        ("LKW solo", "LKW", 1, 15000., 1500., 0., 1000.),
        ("Auflieger", "Auflieger", 1, 20000., 3500., 500., 1000.),
    ]:
        platforms.append({
            "Fuhrenoption": option, "Pritschen_Reihenfolge": order,
            "Pritschenname": name, "Pritsche": name, "Freigabe": True,
            "Länge_mm": 7600., "Breite_mm": width,
            "Max_Höhe_mm": 2800., "Max_Gewicht_kg": mass,
            "Eigengewicht_Pritsche_kg": weight,
            "Überhang_hinten_mm": rear, "Überhang_vorne_mm": front,
            "Kantholz_erste_Lage_mm": 80.,
            "Einlage_zwischen_Lagen_mm": 40.,
            "Einlage_allgemein_mm": 0.,
            "Drehen_90_erlaubt": False, "Runge_aktiv": False,
            "Mindest_Stützbreite_%": 35.,
            "Breite_Bund_auf_schmal_verhindern": case["id"] == "fd_bridge_2450",
            "Auflager_bei_Verladeplanung_beruecksichtigen": True,
            "Auflager_Strenge": "Nur notwendige Auflager",
        })
    standards = {
        "Standard_Kantholz_erste_Lage": 80.,
        "Standard_Einlage_zwischen_Lagen": 40.,
        "Standard_Einlage_allgemein": 0.,
        "Längenversatz_je_Lage": 100.,
    }
    return parts_df, options, pd.DataFrame(platforms), standards


def count(df):
    return 0 if df is None or df.empty else int(len(df))


def run_case(case, mode):
    import bvx_auswertung_streamlit as app

    parts, options, platforms, standards = make_inputs(case)
    settings = {
        "allow_beside": True, "allow_stack": True, "allow_rotation": False,
        "use_bundles": False, "min_support_width_ratio": 0.35,
        "prefer_support_quality": True, "max_fuhren": 50,
        "flexible_lane_compare": mode == "two_lane",
        "prefer_side_balance": mode == "two_lane",
        "flexible_width_compare": mode == "two_lane",
    }
    placements, summary, used, log, units = app.create_variant_a_loading_plan(
        parts, options, platforms, standards, **settings
    )
    if placements is None or placements.empty:
        raise AssertionError("Kein Ladeplan erstellt: " + case["id"] + "/" + mode)
    real = placements[
        ~placements["Typ"].astype(str).isin(HELPERS)
        & placements["Pritsche"].astype(str).ne("NICHT VERLADEN")
    ]
    missing = placements[
        placements["Pritsche"].astype(str).eq("NICHT VERLADEN")
        & ~placements["Typ"].astype(str).isin(HELPERS)
    ]
    # Im Plan muss jedes Quellbauteil genau einmal vorkommen.
    actual_units = sorted(real["Bauteile"].astype(str).tolist())
    original_units = sorted(parts["Bauteilnummer"].astype(str).tolist())
    identity_ok = actual_units == original_units
    real_weights = pd.to_numeric(real["Gewicht_kg"], errors="coerce").fillna(0.)
    max_height = float((
        pd.to_numeric(real["Z_mm"], errors="coerce")
        + pd.to_numeric(real["Höhe_mm"], errors="coerce")
    ).max()) if not real.empty else 0.
    warnings = app.compute_loading_warnings(placements, used)
    return {
        "case": case["id"], "mode": mode,
        "source_units": len(parts), "loaded_units": len(real),
        "unloaded_units": len(missing),
        "identity_ok": identity_ok,
        "total_loaded_mass_kg": round(float(real_weights.sum()), 2),
        "fuhren": count(log), "pritschen": count(used),
        "height_mm": round(max_height, 1),
        "geometry_conflicts": count(app.find_geometry_conflicts(placements, used)),
        "support_conflicts": count(app._pinned_manual_support_chain_issues(placements, used)),
        "physical_conflicts": count(app._pinned_manual_physical_conflicts(placements)),
        "warnings": count(warnings),
        "historical_reference_physical_conflicts": case["reference"]["known_physical_conflicts"],
    }


def build_report():
    cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
    return {
        "schema": 1,
        "cases": [
            run_case(case, mode)
            for case in cases
            for mode in ("standard", "two_lane")
        ],
    }


def compare_reports(before, after):
    old = {(r["case"], r["mode"]): r for r in before["cases"]}
    new = {(r["case"], r["mode"]): r for r in after["cases"]}
    failures = []
    if set(old) != set(new):
        failures.append("Unterschiedliche Referenzfälle")
    for key in sorted(set(old) & set(new)):
        a, b = old[key], new[key]
        label = "/".join(key)
        if not b["identity_ok"] or b["loaded_units"] != b["source_units"]:
            failures.append(label + ": Originalbauteile nicht vollständig/eindeutig")
        for metric in ("geometry_conflicts", "support_conflicts", "physical_conflicts"):
            # Sicherheitsfehler sind niemals durch einen guten Schwerpunkt
            # oder weniger Pritschen kompensierbar.
            if b[metric] > 0:
                failures.append(f"{label}: {metric}={b[metric]} (Sicherheitsfehler)")
        for metric in ("unloaded_units", "fuhren", "pritschen"):
            if b[metric] > a[metric]:
                failures.append(f"{label}: {metric} {a[metric]} -> {b[metric]}")
    return failures


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--compare", nargs=2, type=Path)
    args = parser.parse_args()
    if args.compare:
        a, b = (json.loads(p.read_text(encoding="utf-8")) for p in args.compare)
        errors = compare_reports(a, b)
        for item in b["cases"]:
            old = next((r for r in a["cases"]
                        if (r["case"], r["mode"]) == (item["case"], item["mode"])), {})
            print(f"{item['case']}/{item['mode']}: "
                  f"Fuhren {old.get('fuhren', '?')}->{item['fuhren']}, "
                  f"Pritschen {old.get('pritschen', '?')}->{item['pritschen']}, "
                  f"Kollisionen {old.get('physical_conflicts', '?')}->{item['physical_conflicts']}, "
                  f"Auflagefehler {old.get('support_conflicts', '?')}->{item['support_conflicts']}")
        if errors:
            print("\nNICHT FREIGEGEBEN:")
            for error in errors:
                print(" - " + error)
            return 1
        print("\nFreigaberegeln bestanden (keine statische Transportfreigabe).")
        return 0
    report = build_report()
    content = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content + "\n", encoding="utf-8")
    else:
        print(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
