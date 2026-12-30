"""Flatten dynamic loading towers by using verified free surfaces on lower parts.

Development-only postprocessing of already fully loaded blocks. The original
planner, four-zone solver and loading membership remain untouched. Each
accepted move has strictly lower Z, real >= required bearing, unchanged
lower/long items, correct retrieval order and passes all original validators.
"""
from __future__ import annotations

import pandas as pd

from loading_hybrid_compact import (
    _collision, _cog_deviation, _support_ratio, _HELPERS,
)
from loading_shelf_search import _respects_order


def _unique(values):
    seen = set()
    for value in values:
        v = round(float(value), 1)
        if v not in seen:
            seen.add(v)
            yield v


def _positions_on_surface(part, supporting, others, deck_width, deck_end):
    """Generate anchors at bearing edges and empty-space boundaries.

    For short parts on 8m members, an x at the edge of an already placed
    adjacent part is critical. Centering over a supporter alone would
    produce the same narrow towers as before.
    """
    length = float(part["Länge_mm"])
    width = float(part["Breite_mm"])
    ax = float(supporting["X_mm"])
    ay = float(supporting["Y_mm"])
    sx = float(supporting["Länge_mm"])
    sy = float(supporting["Breite_mm"])
    x_candidates = [ax, ax + sx - length, ax + (sx - length)/2.]
    y_candidates = [ay, ay + sy - width, ay + (sy-width)/2.,
                    0., deck_width-width]
    # Use the free edges of *other* loads at this same height instead of
    # forcing the next part directly on the preceding column.
    target_z = float(supporting["Z_mm"])+float(supporting["Höhe_mm"])
    for row in others:
        rz = float(row["Z_mm"])
        rh = float(row["Höhe_mm"])
        if rz < target_z + float(part["Höhe_mm"]) - .1 and rz+rh > target_z+.1:
            x = float(row["X_mm"])
            lx = float(row["Länge_mm"])
            y = float(row["Y_mm"])
            wy = float(row["Breite_mm"])
            x_candidates.extend((x-length, x+lx))
            y_candidates.extend((y-width, y+wy))
    # Do not place outside the total allowed deck+overhang extent.
    xs = [x for x in _unique(x_candidates) if x >= -.01 and x+length <= deck_end+.01]
    ys = [y for y in _unique(y_candidates) if y >= -.01 and y+width <= deck_width+.01]
    # Avoid huge Cartesian searches when many short pieces share a level.
    for x in xs[:24]:
        for y in ys[:14]:
            yield x, y


def _move_upper_items(rows, deck, ranks, *, geometry, support_chain, physical,
                      min_ratio, max_moves=28, max_trials_per_part=700):
    if not rows or any(str(r.get("Typ")) != "Bauteil" for r in rows):
        return rows, 0
    if len({str(r["Einheit_ID"]) for r in rows}) != len(rows):
        return rows, 0
    if float(deck.get("Einlage_allgemein_mm", 0.) or 0.) > .01:
        # A visible/real insert must never be silently erased.
        return rows, 0
    base = float(deck.get("Kantholz_erste_Lage_mm", 0.) or 0.)
    deck_width = float(deck["Breite_mm"])
    deck_end = (float(deck["Länge_mm"])
                + float(deck.get("Überhang_vorne_mm", 0.) or 0.)
                + float(deck.get("Überhang_hinten_mm", 0.) or 0.))
    baseline = [dict(r) for r in rows]
    current = [dict(r) for r in rows]
    platform_df = pd.DataFrame([deck])

    # Never degrade the *minimum* physical bearing of the starting load.
    initial_min = min(
        _support_ratio(baseline, row, deck, base) for row in baseline
    )
    required_ratio = max(float(min_ratio), min(1., initial_min))
    original_cog = _cog_deviation(baseline, deck)
    min_part_length = min(float(r["Länge_mm"]) for r in rows)
    max_part_length = max(float(r["Länge_mm"]) for r in rows)
    if max_part_length <= 1.4 * min_part_length:
        # The known 2×7 equal-short-element mode is kept identical.
        return rows, 0
    low_cutoff = base + 2. * min(float(r["Höhe_mm"]) for r in rows)
    length_cutoff = 1.7 * min_part_length
    moved = 0

    def valid_move(candidate):
        # The complete standard safety chain remains the final authority.
        df = pd.DataFrame(candidate)
        return (
            _respects_order(df, ranks)
            and geometry(df, platform_df).empty
            and support_chain(df, platform_df).empty
            and physical(df).empty
        )

    for _ in range(max_moves):
        current_height = max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in current)
        moved_this_round = False
        # High short pieces first; do not disturb the longer supporting
        # members, the dynamic base or the first two real lower layers.
        eligible = sorted(
            (r for r in current
             if float(r["Z_mm"]) > low_cutoff + .1
             and float(r["Länge_mm"]) <= length_cutoff + .01),
            key=lambda r: (
                -(float(r["Z_mm"])+float(r["Höhe_mm"])),
                -float(r["Z_mm"]),
                -ranks.get(str(r["Einheit_ID"]), -1),
            ),
        )
        for unit in eligible:
            others = [r for r in current if r["Einheit_ID"] != unit["Einheit_ID"]]
            old_z = float(unit["Z_mm"])
            height = float(unit["Höhe_mm"])
            old_weight = float(unit["Gewicht_kg"])
            best = None
            checked = set()
            trials = 0
            lower_surfaces = sorted(
                (
                    r for r in others
                    if float(r["Z_mm"])+float(r["Höhe_mm"]) < old_z-.1
                ),
                key=lambda r: (
                    float(r["Z_mm"])+float(r["Höhe_mm"]),
                    -float(r["Länge_mm"])*float(r["Breite_mm"]),
                ),
            )
            for supporter in lower_surfaces:
                z = round(float(supporter["Z_mm"])+float(supporter["Höhe_mm"]), 1)
                if z >= old_z - .1:
                    continue
                for x, y in _positions_on_surface(
                    unit, supporter, others, deck_width, deck_end
                ):
                    key = (x, y, z)
                    if key in checked:
                        continue
                    checked.add(key)
                    trials += 1
                    if trials > max_trials_per_part:
                        break
                    proposed = dict(unit, X_mm=x, Y_mm=y, Z_mm=z)
                    if any(_collision(proposed, row) for row in others):
                        continue
                    if _support_ratio(others, proposed, deck, base) + 1e-6 < required_ratio:
                        continue
                    candidate = others + [proposed]
                    # Reject moves which remove bearing from another part.
                    if any(
                        _support_ratio(candidate, r, deck, base) + 1e-6 < required_ratio
                        for r in candidate
                    ):
                        continue
                    dx, dy = _cog_deviation(candidate, deck)
                    if dx > original_cog[0] + 75. or dy > original_cog[1]+50.:
                        continue
                    new_max = max(
                        float(r["Z_mm"])+float(r["Höhe_mm"])
                        for r in candidate
                    )
                    if new_max > current_height + .1:
                        continue
                    score = (
                        new_max,
                        z,  # Prefer horizontal filling lower down.
                        dx + dy,
                        abs(x - float(unit["X_mm"])) + abs(y-float(unit["Y_mm"])),
                    )
                    if best is None or score < best[0]:
                        best = (score, candidate)
                if trials > max_trials_per_part:
                    break
            if best is None:
                continue
            # A valid candidate is committed only after all unchanged
            # validators pass. If the best one fails, retain the old plan.
            candidate = best[1]
            if not valid_move(candidate):
                continue
            current = candidate
            moved += 1
            moved_this_round = True
            break
        if not moved_this_round:
            break
    return current, moved


def distribute_short_parts_on_lower_surfaces(
    placements, platforms, units, *,
    geometry, support_chain, physical, recompute_summary,
    min_support_ratio=.65,
):
    """Run once after the dynamic trip/block solver, not during candidate search.

    Keeps all already loaded parts, long bearers, chosen platforms and
    bottom geometry. If any global check fails, returns the original plan.
    """
    if (placements is None or placements.empty
            or platforms is None or platforms.empty
            or units is None or units.empty
            or "Pritschenblock" not in units.columns):
        return placements, pd.DataFrame(), []
    original = placements.copy()
    output = original.copy()
    report = []
    for _, deck in platforms.iterrows():
        pname = str(deck["Pritsche"])
        mask = output["Pritsche"].astype(str).eq(pname)
        group = output.loc[mask].copy()
        if group.empty or group["Typ"].astype(str).isin(_HELPERS).any():
            continue
        block_units = units.loc[
            units["Pritschenblock"].astype(str).eq(pname)
        ]
        if (len(block_units) != len(group)
                or block_units["Einheit_ID"].astype(str).duplicated().any()):
            continue
        ranks = {
            str(r["Einheit_ID"]): -int(r["Logische_Reihenfolge_im_Block"])
            for _, r in block_units.iterrows()
        }
        if set(group["Einheit_ID"].astype(str)) != set(ranks):
            continue
        original_rows = group.to_dict("records")
        max_before = max(
            float(r["Z_mm"])+float(r["Höhe_mm"])
            for r in original_rows
        )
        improved, moves = _move_upper_items(
            original_rows, deck, ranks,
            geometry=geometry, support_chain=support_chain, physical=physical,
            min_ratio=max(.65, float(min_support_ratio)),
        )
        max_after = max(
            float(r["Z_mm"])+float(r["Höhe_mm"])
            for r in improved
        )
        if moves:
            if max_after > max_before + .1:
                continue
            new_rows = pd.DataFrame(improved)
            output = pd.concat([output.loc[~mask], new_rows],
                               ignore_index=True, sort=False)
            report.append({
                "Pritsche": pname,
                "Höhe vorher mm": round(max_before, 1),
                "Höhe nachher mm": round(max_after, 1),
                "Neu verteilte kurze Elemente": moves,
            })
    if not report:
        return original, recompute_summary(original, platforms), []
    if (not geometry(output, platforms).empty
            or not support_chain(output, platforms).empty
            or not physical(output).empty
            or sorted(output["Einheit_ID"].astype(str).tolist())
            != sorted(original["Einheit_ID"].astype(str).tolist())):
        return original, recompute_summary(original, platforms), []
    return output, recompute_summary(output, platforms), report
