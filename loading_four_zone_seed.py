"""Optional four-position short-base search with full physical reconstruction.

This is deliberately separate from the legacy packing algorithm. The four
footprints are bottom-row candidates, not constraints on upper long bridges.
No changed result is accepted without the caller's complete safety checks.
"""
from __future__ import annotations

from itertools import product

import pandas as pd

from loading_diagnostics import trace_event
from loading_shelf_search import _respects_order


def try_four_zone_short_base(
    records, deck, *, init_platform_state, can_place_stable, commit_place,
    validate, quality, base_default, layer_default, gap_default,
    prevent_wide_on_narrow, min_support_ratio,
    max_unsupported_length_mm, max_unsupported_side_mm,
    max_unsupported_length_percent, max_unsupported_side_percent,
    prefer_support_quality,
):
    """Try two short rows per half, then safely build remaining bridge layers."""
    empty = pd.DataFrame()
    if len(records) < 10:
        return empty, "Fewer than ten units"
    width = float(deck.get("Breite_mm", 0))
    length = float(deck.get("Länge_mm", 0))
    back = float(deck.get("Überhang_hinten_mm", 0))
    height = float(deck.get("Max_Höhe_mm", 0))
    gap = max(0., float(gap_default))
    half = width / 2.
    base_z = float(deck.get("Kantholz_erste_Lage_mm", base_default))
    if min(width, length, height) <= 0:
        return empty, "Invalid platform dimensions"

    first = records[0]
    short_l = float(first["Länge_mm"])
    short_w = float(first["Breite_mm"])
    short_h = float(first["Höhe_mm"])
    if (short_l > length * .55 or short_l < length * .20
            or short_w > half + .01 or short_w < half * .7):
        return empty, "No suitable short pieces"
    if short_l * 2 + gap > length + .01:
        return empty, "Two short pieces do not fit lengthwise"

    # Only a consecutive, uniform lower section may be distributed.
    prefix = []
    for unit in records:
        if (abs(float(unit["Länge_mm"]) - short_l) > 1.
                or abs(float(unit["Breite_mm"]) - short_w) > 1.
                or abs(float(unit["Höhe_mm"]) - short_h) > 1.):
            break
        prefix.append(unit)
    if len(prefix) < 8 or len(prefix) >= len(records):
        return empty, "Insufficient uniform short base"

    # Keep all short members on the *physical* platform, never create a support
    # in the permitted overhang. The two footprints are centred in its length.
    rear_x = back + (length - (2 * short_l + gap)) / 2.
    front_x = rear_x + short_l + gap
    left_y = (half - short_w) / 2.
    right_y = half + (half - short_w) / 2.

    def make_state():
        state = init_platform_state(deck, base_default, layer_default, gap_default)
        state.update({
            "prevent_wide_on_narrow": bool(prevent_wide_on_narrow),
            "min_support_width_ratio": float(min_support_ratio),
            "max_unsupported_length_mm": float(max_unsupported_length_mm),
            "max_unsupported_side_mm": float(max_unsupported_side_mm),
            "max_unsupported_length_percent": float(max_unsupported_length_percent),
            "max_unsupported_side_percent": float(max_unsupported_side_percent),
            "prefer_support_quality": bool(prefer_support_quality),
        })
        return state

    best, best_score, attempts = empty, None, 0
    failures = {}
    sequences = (
        ((0, 0), (1, 0), (0, 1), (1, 1)),
        ((0, 1), (1, 1), (0, 0), (1, 0)),
        ((0, 0), (0, 1), (1, 0), (1, 1)),
        ((1, 0), (1, 1), (0, 0), (0, 1)),
    )
    # Small, fixed search budget; long parts may rest across both footprint
    # columns. Test all orientation and X-choice priorities, not a one-off
    # object rule.
    for sequence, x_preference, y_preference in product(
        sequences, ("middle", "rear", "front"), ("left", "right")
    ):
        state = make_state()
        placed = []
        order = {}
        valid = True
        failure = ''
        for i, unit in enumerate(prefix):
            side, fore = sequence[i % 4]
            stack = i // 4
            x = rear_x if fore == 0 else front_x
            y = left_y if side == 0 else right_y
            z = base_z + stack * short_h
            l, w, h, mass = (float(unit[k]) for k in
                              ("Länge_mm", "Breite_mm", "Höhe_mm", "Gewicht_kg"))
            if not can_place_stable(state, unit, x, y, z, l, w, h, mass):
                failure = 'short_base_' + str(i)
                valid = False
                break
            commit_place(state, unit, x, y, z, l, w, h, 0, "Vier-Zonen-Kurzbasis")
            placed.append((x, y, z, l, w, h))
            order[str(unit["Einheit_ID"])] = i
        if not valid:
            failures[failure] = failures.get(failure, 0) + 1
            continue

        for i, unit in enumerate(records[len(prefix):], len(prefix)):
            l, w, h, mass = (float(unit[k]) for k in
                              ("Länge_mm", "Breite_mm", "Höhe_mm", "Gewicht_kg"))
            if w > half + .01:
                failure = 'wide_upper_' + str(i)
                valid = False
                break
            y_options = (
                max(0., (half - w) / 2.),
                half + max(0., (half - w) / 2.),
            )
            if y_preference == "right":
                y_options = y_options[::-1]
            physical_middle = back + (length - l) / 2.
            xs = {
                physical_middle, back, back + length - l,
                rear_x, front_x,
                rear_x + short_l - l, front_x + short_l - l,
                rear_x + short_l / 2 - l / 2,
                front_x + short_l / 2 - l / 2,
            }
            for px, _py, _pz, pl, _pw, _ph in placed:
                xs.update((px, px + pl - l, px + pl + gap, px - l - gap))
            xs = sorted({
                round(x, 1) for x in xs
                if -0.01 <= x <= back + length + float(deck.get("Überhang_vorne_mm", 0)) - l + .01
            })
            if x_preference == "middle":
                xs.sort(key=lambda x: (abs(x - physical_middle), x))
            elif x_preference == "rear":
                xs.sort()
            else:
                xs.sort(reverse=True)
            options = []
            for y in y_options:
                if y < -.01 or y + w > width + .01:
                    continue
                for x in xs[:18]:
                    intersections = [
                        (pz + ph, pz) for px, py, pz, pl, pw, ph in placed
                        if min(x + l, px + pl) > max(x, px) + .1
                        and min(y + w, py + pw) > max(y, py) + .1
                    ]
                    z = max([base_z] + [upper for upper, _ in intersections])
                    if z + h > height + .01:
                        continue
                    attempts += 1
                    if not can_place_stable(state, unit, x, y, z, l, w, h, mass):
                        continue
                    # Physical load height first; then smooth X/Y position.
                    # Deliberately avoid a preference for reusing one tower.
                    score = (
                        z, abs(x + l / 2. - (back + length / 2.)),
                        abs(y + w / 2. - half), x,
                    )
                    options.append((score, x, y, z))
            if not options:
                failure = 'upper_no_options_' + str(i)
                valid = False
                break
            _, x, y, z = min(options)
            commit_place(state, unit, x, y, z, l, w, h, 0,
                         "Vier-Zonen-Brueckenlage")
            placed.append((x, y, z, l, w, h))
            order[str(unit["Einheit_ID"])] = i

        if not valid:
            failures[failure] = failures.get(failure, 0) + 1
            continue
        candidate = pd.DataFrame(state["placements"])
        real = candidate[candidate["Typ"].astype(str).isin(("Bauteil", "Bund"))]
        wanted_ids = sorted(str(r["Einheit_ID"]) for r in records)
        if sorted(real["Einheit_ID"].astype(str).tolist()) != wanted_ids:
            failures['identity'] = failures.get('identity', 0) + 1
            continue
        if not _respects_order(real, order):
            failures['order'] = failures.get('order', 0) + 1
            continue
        if not validate(candidate):
            failures['validation'] = failures.get('validation', 0) + 1
            continue
        score = float(quality(candidate, deck)["score"])
        if best_score is None or score < best_score:
            best, best_score = candidate, score
    trace_event("Vier_Zonen_Kurzbasis", Pritsche=str(deck.get("Pritsche", "")),
                Kurzteile=len(prefix), Platzierungspruefungen=attempts,
                Gueltig=not best.empty, Bewertung=best_score, Fehler=failures)
    return best, ("Four-zone short base validated" if not best.empty
                  else "No valid four-zone bridge layout")
