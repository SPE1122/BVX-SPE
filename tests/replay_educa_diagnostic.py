"""Replay the 2026-12-29 Educa diagnostic with its original CSV inputs/settings.

Usage: python tests/replay_educa_diagnostic.py --output ../educa-replay.json

This test uses anonymized *exact input columns, row order and numeric values*
from the diagnostic ZIP. It does not silently substitute synthetic pieces.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from educa_20261229_inputs import load_diagnostic_inputs


def input_frames():
    raw = load_diagnostic_inputs()
    parts = pd.read_csv(io.StringIO(raw["parts_csv"]), keep_default_na=False)
    options = pd.read_csv(io.StringIO(raw["options_csv"]), keep_default_na=False)
    platforms = pd.read_csv(io.StringIO(raw["platforms_csv"]), keep_default_na=False)
    # Numbers, booleans and ordering originate in the diagnostic export.
    for df in (parts, options, platforms):
        for col in df.columns:
            if col in ("Freigabe", "Freigegeben", "Wiederholen_bis_alles_verladen",
                       "Drehen_90_erlaubt", "Runge_aktiv",
                       "Breite_Bund_auf_schmal_verhindern",
                       "Auflager_bei_Verladeplanung_beruecksichtigen"):
                df[col] = df[col].astype(str).str.lower().eq("true")
    return parts, options, platforms, raw["standards"], raw["settings"]


def report():
    import bvx_auswertung_streamlit as app
    parts, options, platforms, standards, settings = input_frames()
    if len(parts) != 22 or len(platforms) != 4:
        raise AssertionError("Diagnostic input was not preserved exactly")
    # In the exported UI settings the requested main attribute was
    # 'Bauteilnummer', ascending; ties preserve the original input row order.
    if settings["main_attr"] != "Bauteilnummer" or settings["main_direction"] != "aufsteigend":
        raise AssertionError("Sort mode no longer matches the captured calculation")
    parts = parts.sort_values("Bauteilnummer", ascending=True, kind="stable").reset_index(drop=True)
    common = dict(
        allow_beside=settings["allow_beside"],
        allow_stack=settings["allow_stack"],
        allow_rotation=settings["allow_rotation"],
        center_geometric=settings["center_geometric"],
        max_fuhren=settings["max_fuhren"],
        use_bundles=settings["use_bundles"],
        max_bundle_weight=settings["max_bundle_weight"],
        bundle_spacer_height=settings["bundle_spacer_height"],
        general_spacer_height=settings["general_spacer_height"],
        same_height=settings["same_height"],
        same_width=settings["same_width"],
        same_quality=settings["same_quality"],
        same_profile=settings["same_profile"],
        label_attr=settings["label_attr"],
        same_attrs=list(settings["bundle_match_attrs"]),
        bundle_order_flex_percent=settings["bundle_order_flex_percent"],
        prevent_wide_on_narrow=settings["prevent_wide_on_narrow"],
        min_support_width_ratio=settings["min_support_width_percent"] / 100.,
        max_unsupported_length_percent=settings["max_unsupported_length_percent"],
        max_unsupported_side_percent=settings["max_unsupported_side_percent"],
        prefer_length_before_stack=settings["try_length_first_compare"],
        fuhre_split_attr=settings["effective_fuhre_split_attr"],
        fill_remainder_next_group=settings["fill_remainder_next_group"],
        prefer_stable_option=settings["compact_transport_strategy"],
        enable_area_search=settings["enable_area_search"],
        prefer_support_quality=settings["prefer_support_quality"],
        enable_multilayer_compaction=settings["enable_multilayer_compaction"],
        avoid_unnecessary_overhang=settings["avoid_unnecessary_overhang"],
    )
    # Reproduce the UI's STANDARD and optional ALTERNATIVE computations
    # independently; the UI comparison is not part of this callable.
    out = {}
    seed_trace = []
    try:
        import loading_four_zone_seed as seed_module
    except ImportError:
        seed_module = None
    if seed_module is not None:
        original_trace = seed_module.trace_event
        def collect_seed_trace(event, **details):
            if event in ("Vier_Zonen_Kurzbasis", "Vier_Zonen_Kurzbasis_Vergleich"):
                seed_trace.append({"stage": event, **details})
            return original_trace(event, **details)
        seed_module.trace_event = collect_seed_trace
        import verlade_varianten_flex as flex_module
        flex_trace_original = flex_module.trace_event
        def collect_flex_trace(event, **details):
            if event.startswith("Vier_Zonen_Kurzbasis"):
                seed_trace.append({"stage": event, **details})
            return flex_trace_original(event, **details)
        flex_module.trace_event = collect_flex_trace
    for mode in ("standard", "alternative", "four_zone"):
        args = dict(common)
        args.update(
            four_zone_compare=(mode == "four_zone"),
            flexible_lane_compare=bool(settings["flexible_lane_compare"] if mode == "alternative" else False),
            flexible_width_compare=bool(settings["flexible_width_compare"] if mode == "alternative" else False),
            prefer_side_balance=bool(settings["prefer_side_balance"] if mode == "alternative" else False),
        )
        placements, _, used, log, _ = app.create_variant_a_loading_plan(
            parts, options, platforms, standards, **args
        )
        real = placements[
            placements["Typ"].apply(app._is_real_load_type_value)
            & placements["Pritsche"].astype(str).ne("NICHT VERLADEN")
        ]
        conflicts = app._pinned_manual_physical_conflicts(placements)
        import verlade_varianten_flex as variants
        pairs = sum(variants.laengspaare_je_seite(placements, deck)
                    for _, deck in used.iterrows())
        height = float((real["Z_mm"] + real["Höhe_mm"]).max()) if not real.empty else 0.
        out[mode] = {
            "front_rear_pair_sides": int(pairs),
            "max_load_height_mm": round(height, 1),
            "fuhren": len(log), "pritschen": len(used),
            "placed_units": len(real),
            "unloaded_units": int((
                placements["Pritsche"].astype(str).eq("NICHT VERLADEN")
                & placements["Typ"].apply(app._is_real_load_type_value)
            ).sum()),
            "physical_collisions": len(conflicts),
            "physical_collision_pairs": conflicts["Einheit_ID"].astype(str).tolist() if not conflicts.empty else [],
            "geometry_conflicts": len(app.find_geometry_conflicts(placements, used)),
            "support_conflicts": len(app._pinned_manual_support_chain_issues(placements, used)),
            "platform_names": used["Pritsche"].astype(str).tolist(),
            "four_zone_search_trace": list(seed_trace),
        }
        seed_trace.clear()
    return {
        "reference": "2026-12-29, Educa diagnostic, anonymized inputs",
        "original_export": {
            "standard_fuhren": 1, "standard_pritschen": 1,
            "physical_collisions_final": 6,
            "note": "Original report checks UI-final placements; here the two planner candidates are checked before final UI display edits."
        },
        "settings": {
            "main_attr": settings["main_attr"],
            "main_direction": settings["main_direction"],
            "flexible_lane_compare": settings["flexible_lane_compare"],
            "flexible_width_compare": settings["flexible_width_compare"],
            "prefer_side_balance": settings["prefer_side_balance"],
            "prevent_wide_on_narrow": settings["prevent_wide_on_narrow"],
            "consider_generated_supports": settings["consider_generated_supports"],
        },
        "results": out
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = report()
    encoded = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    # Replay produces evidence even when the OLD baseline is unsafe.
    # The mandatory safety gate is in the comparing workflow step.
    for key, item in result["results"].items():
        if item["physical_collisions"] or item["geometry_conflicts"] or item["support_conflicts"]:
            print("SICHERHEITSFEHLER im", key, file=sys.stderr)
