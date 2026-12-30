"""Dynamische Laengsverladung (Entwicklung): variable Stapelzahl je Laengsseite.

Unabhaengig vom eingefrorenen Original- und Vier-Zonen-Verfahren.
Die Suchstrategie setzt zuerst echte Stellflaechen auf der Pritsche,
dann verteilt sie die Verladeeinheiten gleichmaessig lagenweise.
Es gelten ausschliesslich physikalisch nachgepruefte Positionen.
"""
from __future__ import annotations

import math
import pandas as pd

from loading_shelf_search import _respects_order


_HELPERS = frozenset({"Unterbau", "Kantholz", "Bundeinlage", "Einlage", "Lagenholz"})


def calculate_dynamic_longitudinal(
    physical_units, platform, *,
    init_platform_state, can_place_stable, commit_place,
    find_geometry_conflicts, support_chain_issues, physical_conflicts,
    recompute_summary, base_default, layer_default, gap_default,
    min_support_ratio, prevent_wide_on_narrow,
    max_unsupported_length_mm, max_unsupported_side_mm,
    max_unsupported_length_percent, max_unsupported_side_percent,
):
    """Compute 2 x N real footprints; return empty rather than legacy fallback.

    First version targets equal-width/short pieces. Variable lengths can
    share a footprint only if they fit the largest unit's reserved length.
    No rotations, speculative bridging, or reordering of Bauteile.
    """
    empty = pd.DataFrame()
    if physical_units is None or physical_units.empty:
        return empty, empty, "Keine Einheiten"

    records = [row for _, row in physical_units.iterrows()]
    lengths = [float(r["Länge_mm"]) for r in records]
    widths = [float(r["Breite_mm"]) for r in records]
    heights = [float(r["Höhe_mm"]) for r in records]
    if not all(x > 0 for x in lengths + widths + heights):
        return empty, empty, "Ungültige Abmessungen"
    max_length = max(lengths)
    max_width = max(widths)
    deck_length = float(platform.get("Länge_mm", 0))
    deck_width = float(platform.get("Breite_mm", 0))
    deck_height = float(platform.get("Max_Höhe_mm", 0))
    back = float(platform.get("Überhang_hinten_mm", 0))
    gap = max(0.0, float(gap_default))
    base_z = float(platform.get("Kantholz_erste_Lage_mm", base_default))
    # Die gemeinsame Sicherheitsprüfung unterscheidet Bauteile und Bunde:
    # zwischen Einzelbauteilen gilt die allgemeine Einlage, bei Bunden
    # die Bund-Einlage. Eine fiktive 40-mm-Lücke ist kein Auflager.
    general_spacer = max(0.0, float(platform.get("Einlage_allgemein_mm", 0.0)))
    bundle_spacer = max(0.0, float(platform.get("Einlage_zwischen_Lagen_mm", layer_default)))
    if deck_length <= 0 or deck_width <= 0 or deck_height <= 0:
        return empty, empty, "Ungültige Pritsche"

    # Zwei Breitenbahnen, unabhaengig von der verfuegbaren X-Position.
    # Eine dritte Spur wird nicht stillschweigend hinzugenommen.
    if 2.0 * max_width > deck_width + .01:
        return empty, empty, "Zwei Breitenbahnen passen nicht auf diese Pritsche"
    lane_positions = ((deck_width / 2. - max_width) / 2.,
                      deck_width / 2. + (deck_width / 2. - max_width) / 2.)
    slots_per_lane = int(math.floor((deck_length + gap + 0.01) / (max_length + gap)))
    if slots_per_lane < 2:
        return empty, empty, "Keine zwei Längspositionen möglich"

    # Maximal eine Grundposition je tatsächlich vorhandener Einheit.
    slots_per_lane = min(slots_per_lane, max(2, math.ceil(len(records) / 2)))
    used_span = slots_per_lane * max_length + (slots_per_lane - 1) * gap
    x0 = back + (deck_length - used_span) / 2.
    xs = [x0 + idx * (max_length + gap) for idx in range(slots_per_lane)]
    xs = [round(x, 1) for x in xs]
    # Symmetrische Reihenfolge reduziert die Schwerpunktabweichung, auch
    # wenn die letzte Lage nicht alle Positionen vollstaendig besetzt.
    longitudinal_order = []
    for k in range((slots_per_lane + 1) // 2):
        longitudinal_order.append(k)
        mate = slots_per_lane - 1 - k
        if mate != k:
            longitudinal_order.append(mate)
    footprint_order = [(idx, lane) for idx in longitudinal_order for lane in (0, 1)]

    state = init_platform_state(platform, base_default, layer_default, gap_default)
    state.update({
        "prevent_wide_on_narrow": bool(prevent_wide_on_narrow),
        "min_support_width_ratio": float(min_support_ratio),
        "max_unsupported_length_mm": float(max_unsupported_length_mm),
        "max_unsupported_side_mm": float(max_unsupported_side_mm),
        "max_unsupported_length_percent": float(max_unsupported_length_percent),
        "max_unsupported_side_percent": float(max_unsupported_side_percent),
        "prefer_support_quality": True,
    })
    previous = {}
    for unit_index, unit in enumerate(records):
        pos, lane = footprint_order[unit_index % len(footprint_order)]
        length = float(unit["Länge_mm"])
        width = float(unit["Breite_mm"])
        height = float(unit["Höhe_mm"])
        weight = float(unit["Gewicht_kg"])
        # Every unit remains inside its reserved footprint, centered on its
        # predecessor. No virtual support may occupy the overhang.
        x = round(xs[pos] + (max_length - length) / 2., 1)
        y = round(lane_positions[lane] + (max_width - width) / 2., 1)
        prev = previous.get((pos, lane))
        layer_insert = bundle_spacer if str(unit.get("Typ", "")) == "Bund" else general_spacer
        z = base_z if prev is None else prev[0] + prev[1] + layer_insert
        z = round(z, 1)
        if z + height > deck_height + .01:
            return empty, empty, "Maximale Ladehöhe überschritten"
        if not can_place_stable(state, unit, x, y, z, length, width, height, weight):
            return empty, empty, "Auflage oder Kollision verhindert dynamische Position"
        commit_place(state, unit, x, y, z, length, width, height, 0,
                     "Dynamische Laengsverladung")
        previous[(pos, lane)] = (z, height)

    candidate = pd.DataFrame(state["placements"])
    if candidate.empty or "Typ" not in candidate.columns:
        return empty, empty, "Kein vollständiger Ladeplan"
    real = candidate.loc[~candidate["Typ"].astype(str).isin(_HELPERS)].copy()
    wanted = sorted(str(row["Einheit_ID"]) for row in records)
    ranks = {str(row["Einheit_ID"]): i for i, row in enumerate(records)}
    if sorted(real["Einheit_ID"].astype(str).tolist()) != wanted:
        return empty, empty, "Nicht alle Verladeeinheiten berücksichtigt"
    if not _respects_order(real, ranks):
        return empty, empty, "Reihenfolge / Auflage unzulässig"
    deck_df = pd.DataFrame([platform])
    geometry_problems = find_geometry_conflicts(candidate, deck_df)
    support_problems = support_chain_issues(candidate, deck_df)
    physical_problems = physical_conflicts(candidate)
    if (not geometry_problems.empty or not support_problems.empty
            or not physical_problems.empty):
        return empty, empty, (
            "Sicherheitsprüfung nicht bestanden: "
            f"Geometrie={len(geometry_problems)}, "
            f"Auflagekette={len(support_problems)}, "
            f"Kollision={len(physical_problems)}"
        )
    candidate.attrs["dynamic_longitudinal"] = {
        "lanes": 2,
        "positions_per_lane": slots_per_lane,
        "footprints": len(footprint_order),
        "pieces": len(records),
    }
    return candidate, recompute_summary(candidate, deck_df), (
        f"Dynamische Laengsverladung: 2 × {slots_per_lane} "
        f"= {2 * slots_per_lane} Stellpositionen"
    )
