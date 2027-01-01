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


def _calculate_variable_longitudinal(
    physical_units, platform, *,
    init_platform_state, can_place_stable, commit_place,
    find_geometry_conflicts, support_chain_issues, physical_conflicts,
    recompute_summary, base_default, layer_default, gap_default,
    min_support_ratio, prevent_wide_on_narrow,
    max_unsupported_length_mm, max_unsupported_side_mm,
    max_unsupported_length_percent, max_unsupported_side_percent,
):
    """Variable 1/2-lane, mixed-length layout, maintaining incoming loading order.

    Every new item is placed on a real deck footprint if possible; only then
    on verified existing load surfaces. No imaginary supports or rotations.
    The whole result must pass the same physical chain/geometry checks as the
    existing planner. The original and independent four-zone modes are untouched.
    """
    empty = pd.DataFrame()
    if physical_units is None or physical_units.empty:
        return empty, empty, "Keine Verladeeinheiten"
    records = [row for _, row in physical_units.iterrows()]
    deck_length = float(platform.get("Länge_mm", 0.) or 0.)
    deck_width = float(platform.get("Breite_mm", 0.) or 0.)
    deck_height = float(platform.get("Max_Höhe_mm", 0.) or 0.)
    rear = float(platform.get("Überhang_hinten_mm", 0.) or 0.)
    front = float(platform.get("Überhang_vorne_mm", 0.) or 0.)
    if min(deck_length, deck_width, deck_height) <= 0:
        return empty, empty, "Pritschenabmessungen ungültig"
    gap = max(0., float(gap_default))
    half = deck_width / 2.
    base_z = float(platform.get("Kantholz_erste_Lage_mm", base_default))
    bundle_spacer = max(0., float(platform.get("Einlage_zwischen_Lagen_mm", layer_default)))
    general_spacer = max(0., float(platform.get("Einlage_allgemein_mm", 0.) or 0.))
    deck_end = rear + deck_length
    effective_end = rear + deck_length + front
    max_used_height = base_z
    state = init_platform_state(platform, base_default, layer_default, gap_default)
    # This experimental search builds only real, geometrically supported
    # stacks. Disallow synthetic bearers; it never weakens the mandatory
    # support ratio to accommodate a part.
    state.update({
        "consider_generated_supports": False,
        "prevent_wide_on_narrow": True,
        "min_support_width_ratio": max(
            .65, float(min_support_ratio),
            float(platform.get("Mindest_Stützbreite_%", 65.) or 65.) / 100.,
        ),
        "max_unsupported_length_mm": float(max_unsupported_length_mm),
        "max_unsupported_side_mm": float(max_unsupported_side_mm),
        "max_unsupported_length_percent": float(max_unsupported_length_percent),
        "max_unsupported_side_percent": float(max_unsupported_side_percent),
        "prefer_support_quality": True,
    })
    lane_cursor = [rear, rear]
    real_rows = []

    def overlaps_2d(row, x, y, length, width):
        return (min(float(row["X_mm"]) + float(row["Länge_mm"]), x + length)
                > max(float(row["X_mm"]), x) + .1
                and min(float(row["Y_mm"]) + float(row["Breite_mm"]), y + width)
                > max(float(row["Y_mm"]), y) + .1)

    def safe_candidate(unit, x, y, z, length, width, height, weight):
        # Negative X/side overhang is never permitted. Lengthwise overhang
        # is bounded by platform front/rear allowances.
        if (x < -0.01 or y < -.01 or x + length > effective_end + .01
                or y + width > deck_width + .01 or z + height > deck_height + .01):
            return False
        # The legacy shared support checker considers the highest support
        # plane *globally*. For variable-height columns it must inspect only
        # supports physically underneath the candidate's actual footprint.
        # Its collision/weight/Runge checks remain unchanged.
        local = dict(state)
        local["placements"] = [
            r for r in state["placements"]
            if overlaps_2d(r, x, y, length, width)
        ]
        return bool(can_place_stable(
            local, unit, x, y, z, length, width, height, weight
        ))

    for unit_idx, unit in enumerate(records):
        length = float(unit.get("Länge_mm", 0.) or 0.)
        width = float(unit.get("Breite_mm", 0.) or 0.)
        height = float(unit.get("Höhe_mm", 0.) or 0.)
        weight = float(unit.get("Gewicht_kg", 0.) or 0.)
        if (min(length, width, height) <= 0. or width > deck_width + .01
                or length > deck_length + rear + front + .01):
            return empty, empty, f"Bauteil {unit_idx + 1}: Abmessungen passen nicht"
        declared_spacer = float(unit.get("Einlage_unten_mm", 0.) or 0.)
        insert = (declared_spacer if declared_spacer > 0 else
                  (bundle_spacer if str(unit.get("Typ", "")) == "Bund"
                   else general_spacer))

        # Try real deck positions first. Lane widths are independent of one
        # another; no max-length assumption and no need for two rows.
        ground = []
        if width <= half + .01:
            for lane in (0, 1):
                cursor_x = lane_cursor[lane]
                y = (half - width) / 2. + lane * half
                xs = [cursor_x]
                if length > deck_length + .01:
                    # Deck coordinates include the permitted rear overhang
                    # BEFORE the actual deck. Starting a 8000-mm bundle at
                    # X=rear on a 7600-mm deck always overruns by 400 mm,
                    # even if 2000 mm of rear overhang is allowed.
                    # Slide the *whole* unit into the real permitted span.
                    # can_place_stable still vetoes collision and support.
                    x_rear = max(0., deck_end - length)
                    if x_rear < cursor_x - .01:
                        xs.append(x_rear)
                for x in xs:
                    if x + length <= deck_end + .01:
                        projected = list(lane_cursor)
                        projected[lane] = max(cursor_x, x + length + gap)
                        score = (max(projected), abs(projected[0] - projected[1]),
                                 float(lane), float(x))
                        ground.append((score, x, y, lane))
        else:
            cursor_x = max(lane_cursor)
            xs = [cursor_x]
            if length > deck_length + .01:
                x_rear = max(0., deck_end - length)
                if x_rear < cursor_x - .01:
                    xs.append(x_rear)
            for x in xs:
                if x + length <= deck_end + .01:
                    ground.append(((max(cursor_x, x + length + gap), 0., 2., x),
                                   x, (deck_width - width) / 2., 2))
        ground.sort(key=lambda item: item[0])
        found = None
        for _, x, y, lane in ground:
            if safe_candidate(unit, x, y, base_z, length, width, height, weight):
                found = (x, y, base_z, lane, True)
                break

        if found is None:
            # Search actual exposed support surfaces; allow a longer piece
            # above shorter ones only when the measured overlap is sufficient.
            # Candidate support planes may differ between neighboring stacks.
            best = None
            for below in real_rows:
                top = float(below["Z_mm"]) + float(below["Höhe_mm"])
                z = top + insert
                if z + height > deck_height + .01:
                    continue
                bx = float(below["X_mm"])
                by = float(below["Y_mm"])
                bl = float(below["Länge_mm"])
                bw = float(below["Breite_mm"])
                x = max(0., min(effective_end - length,
                                bx + (bl - length) / 2.))
                if width <= half + .01:
                    if bw > half + .01:
                        ys = [(half - width) / 2., half + (half - width) / 2.]
                    else:
                        ys = [max(0., min(deck_width - width,
                                         by + (bw - width) / 2.))]
                else:
                    ys = [(deck_width - width) / 2.]
                for y in ys:
                    x = round(x, 1)
                    y = round(y, 1)
                    z = round(z, 1)
                    if not safe_candidate(unit, x, y, z, length, width, height, weight):
                        continue
                    # Keep the maximum stack height low and the footprint
                    # weight near the physical center where possible.
                    score = (max(max_used_height, z + height),
                             abs((x + length / 2.) - (rear + deck_length / 2.)),
                             abs((y + width / 2.) - deck_width / 2.), z)
                    if best is None or score < best[0]:
                        best = (score, (x, y, z, None, False))
            if best is not None:
                found = best[1]

        if found is None:
            return empty, empty, (
                f"Bauteil {unit_idx + 1}: keine sichere freie "
                "Grund- oder Stapelposition"
            )
        x, y, z, lane, on_deck = found
        # Normal physical placement routine, including the unchanged weight
        # accounting and row schema consumed by PDF/Excel exports.
        row = commit_place(state, unit, x, y, z, length, width, height,
                           0, "Dynamische Längsverladung")
        real_rows.append(row)
        max_used_height = max(max_used_height, z + height)
        if on_deck:
            if lane == 2:
                lane_cursor = [x + length + gap, x + length + gap]
            else:
                lane_cursor[lane] = x + length + gap

    candidate = pd.DataFrame(state["placements"])
    real = candidate.loc[
        ~candidate["Typ"].astype(str).isin(_HELPERS)
    ].copy()
    wanted = sorted(str(u["Einheit_ID"]) for u in records)
    if sorted(real["Einheit_ID"].astype(str).tolist()) != wanted:
        return empty, empty, "Bauteile unvollständig oder doppelt"
    ranks = {str(u["Einheit_ID"]): idx for idx, u in enumerate(records)}
    if not _respects_order(real, ranks):
        return empty, empty, "Verladereihenfolge verletzt"
    deck_df = pd.DataFrame([platform])
    geometry = find_geometry_conflicts(candidate, deck_df)
    support = support_chain_issues(candidate, deck_df)
    physical = physical_conflicts(candidate)
    if not geometry.empty or not support.empty or not physical.empty:
        return empty, empty, (
            "Sicherheitsprüfung nicht bestanden: "
            f"Geometrie={len(geometry)}, Auflage={len(support)}, "
            f"physisch={len(physical)}"
        )
    base_rows = real.loc[real["Z_mm"].astype(float) <= base_z + 1.]
    candidate.attrs["dynamic_longitudinal"] = {
        "lanes": 2,
        "base_footprints": int(len(base_rows)),
        "pieces": int(len(records)),
        "max_load_height_mm": round(max_used_height, 1),
    }
    return candidate, recompute_summary(candidate, deck_df), (
        f"Dynamische Längsverladung: {len(base_rows)} Grundpositionen, "
        f"{len(records)} Bauteile"
    )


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
    # Keep the previously verified 2×N layout identical for short, equal
    # pieces. Mixed dimensions or lengths that do not allow two positions
    # instead use the new, variable-footprint search.
    deck_length_for_dispatch = float(platform.get("Länge_mm", 0.) or 0.)
    if (max(lengths) - min(lengths) > .01
            or max(widths) - min(widths) > .01
            or max_length * 2. + max(0., float(gap_default)) > deck_length_for_dispatch + .01):
        return _calculate_variable_longitudinal(
            physical_units, platform,
            init_platform_state=init_platform_state,
            can_place_stable=can_place_stable,
            commit_place=commit_place,
            find_geometry_conflicts=find_geometry_conflicts,
            support_chain_issues=support_chain_issues,
            physical_conflicts=physical_conflicts,
            recompute_summary=recompute_summary,
            base_default=base_default, layer_default=layer_default,
            gap_default=gap_default,
            min_support_ratio=min_support_ratio,
            prevent_wide_on_narrow=prevent_wide_on_narrow,
            max_unsupported_length_mm=max_unsupported_length_mm,
            max_unsupported_side_mm=max_unsupported_side_mm,
            max_unsupported_length_percent=max_unsupported_length_percent,
            max_unsupported_side_percent=max_unsupported_side_percent,
        )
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
