"""Development-only hybrid: preserve the dynamic lower deck, compact upper parts.

Uses a completed, already validated dynamic plan as the starting point.
A move is accepted only if the load height falls and all existing safety
validators still pass. It never changes platform/trip membership, dimensions,
units, sequence, lower two layers or physical bearing requirements.
"""
from __future__ import annotations

import pandas as pd

from loading_shelf_search import _respects_order

_HELPERS = frozenset(("Unterbau", "Kantholz", "Bundeinlage", "Einlage", "Lagenholz"))


def _overlap_1d(a, b, c, d):
    return min(b, d) - max(a, c) > 0.1


def _overlap_xy(a, b):
    return (
        _overlap_1d(float(a["X_mm"]), float(a["X_mm"])+float(a["Länge_mm"]),
                    float(b["X_mm"]), float(b["X_mm"])+float(b["Länge_mm"]))
        and _overlap_1d(float(a["Y_mm"]), float(a["Y_mm"])+float(a["Breite_mm"]),
                        float(b["Y_mm"]), float(b["Y_mm"])+float(b["Breite_mm"]))
    )


def _collision(a, b):
    return _overlap_xy(a, b) and _overlap_1d(
        float(a["Z_mm"]), float(a["Z_mm"])+float(a["Höhe_mm"]),
        float(b["Z_mm"]), float(b["Z_mm"])+float(b["Höhe_mm"]),
    )


def _union_area(rectangles):
    """Exact union for the small, axis-aligned bearing rectangles."""
    if not rectangles:
        return 0.
    edges = sorted({v for r in rectangles for v in (r[0], r[1])})
    area = 0.
    for a, b in zip(edges, edges[1:]):
        if b <= a:
            continue
        ys = sorted(
            (r[2], r[3]) for r in rectangles
            if r[0] <= a + .001 and r[1] >= b - .001
            and r[3] > r[2]
        )
        if not ys:
            continue
        lo, hi = ys[0]
        covered = 0.
        for y0, y1 in ys[1:]:
            if y0 > hi:
                covered += max(0., hi - lo)
                lo, hi = y0, y1
            else:
                hi = max(hi, y1)
        covered += max(0., hi - lo)
        area += (b - a) * covered
    return area


def _support_ratio(others, part, deck, base_z):
    x = float(part["X_mm"])
    y = float(part["Y_mm"])
    z = float(part["Z_mm"])
    length = float(part["Länge_mm"])
    width = float(part["Breite_mm"])
    if length <= 0 or width <= 0:
        return 0.
    x1, y1 = x + length, y + width
    if z <= base_z + .1:
        deck_start = float(deck.get("Überhang_hinten_mm", 0.) or 0.)
        deck_end = deck_start + float(deck["Länge_mm"])
        support = max(0., min(x1, deck_end)-max(x, deck_start))
        support *= max(0., min(y1, float(deck["Breite_mm"]))-max(0., y))
        return min(1., support / (length * width))
    rectangles = []
    for row in others:
        if row["Einheit_ID"] == part["Einheit_ID"]:
            continue
        if abs(float(row["Z_mm"])+float(row["Höhe_mm"])-z) > .2:
            continue
        ax = max(x, float(row["X_mm"]))
        bx = min(x1, float(row["X_mm"])+float(row["Länge_mm"]))
        ay = max(y, float(row["Y_mm"]))
        by = min(y1, float(row["Y_mm"])+float(row["Breite_mm"]))
        if bx > ax and by > ay:
            rectangles.append((ax, bx, ay, by))
    return min(1., _union_area(rectangles) / (length * width))


def _cog_deviation(rows, deck):
    total = sum(float(r["Gewicht_kg"]) for r in rows)
    if total <= 0:
        return float("inf"), float("inf")
    cx = sum((float(r["X_mm"])+float(r["Länge_mm"])/2.)
             * float(r["Gewicht_kg"]) for r in rows) / total
    cy = sum((float(r["Y_mm"])+float(r["Breite_mm"])/2.)
             * float(r["Gewicht_kg"]) for r in rows) / total
    target_x = float(deck["Länge_mm"])/2. + float(deck.get("Überhang_hinten_mm", 0.) or 0.)
    target_y = float(deck["Breite_mm"])/2.
    return abs(cx-target_x), abs(cy-target_y)


def _improve_one(rows, deck, ranks, *, geometry, support_chain, physical,
                 min_ratio, max_moves=5, max_tries=1600):
    if not rows or any(str(r.get("Typ")) != "Bauteil" for r in rows):
        return rows, 0
    if len(set(str(r["Einheit_ID"]) for r in rows)) != len(rows):
        return rows, 0
    base_z = float(deck.get("Kantholz_erste_Lage_mm", 0.) or 0.)
    if float(deck.get("Einlage_allgemein_mm", 0.) or 0.) > .01:
        # Never erase an actual required layer spacer.
        return rows, 0
    baseline_deviation = _cog_deviation(rows, deck)
    deck_width = float(deck["Breite_mm"])
    end_x = float(deck["Länge_mm"]) + float(deck.get("Überhang_hinten_mm", 0.) or 0.) + float(deck.get("Überhang_vorne_mm", 0.) or 0.)
    platform_frame = pd.DataFrame([deck])
    placements = [dict(r) for r in rows]
    moved = 0

    for _ in range(max_moves):
        old_height = max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in placements)
        best = None
        attempts = 0
        # A single highest part must be moved for the total height to fall.
        # Keep the bottom two layers fixed, including the dynamic short base.
        top = [r for r in placements
               if abs(float(r["Z_mm"])+float(r["Höhe_mm"])-old_height) < .2
               and float(r["Z_mm"]) > base_z + 2*float(r["Höhe_mm"])-.1]
        if len(top) != 1:
            break
        unit = top[0]
        others = [r for r in placements if r["Einheit_ID"] != unit["Einheit_ID"]]
        length = float(unit["Länge_mm"])
        width = float(unit["Breite_mm"])
        height = float(unit["Höhe_mm"])
        tried = set()
        for support in others:
            z = round(float(support["Z_mm"])+float(support["Höhe_mm"]), 1)
            if z >= float(unit["Z_mm"])-.1:
                continue
            xs = (
                float(support["X_mm"]),
                float(support["X_mm"])+float(support["Länge_mm"])-length,
                float(support["X_mm"])+(float(support["Länge_mm"])-length)/2.,
            )
            ys = (
                float(support["Y_mm"]),
                float(support["Y_mm"])+float(support["Breite_mm"])-width,
                float(support["Y_mm"])+(float(support["Breite_mm"])-width)/2.,
                0., deck_width-width,
            )
            for x in xs:
                for y in ys:
                    x, y = round(x, 1), round(y, 1)
                    if (x < -.01 or y < -.01 or x+length > end_x+.01
                            or y+width > deck_width+.01):
                        continue
                    key = (x, y, z)
                    if key in tried:
                        continue
                    tried.add(key)
                    attempts += 1
                    if attempts > max_tries:
                        break
                    proposed = dict(unit, X_mm=x, Y_mm=y, Z_mm=z)
                    if any(_collision(proposed, other) for other in others):
                        continue
                    if _support_ratio(others, proposed, deck, base_z) + 1e-6 < min_ratio:
                        continue
                    candidate = others + [proposed]
                    # Prevent both reordering and any formerly supported part
                    # losing its real bearing surface.
                    if not _respects_order(pd.DataFrame(candidate), ranks):
                        continue
                    if any(
                        _support_ratio(candidate, r, deck, base_z)+1e-6 < min_ratio
                        for r in candidate
                    ):
                        continue
                    new_height = max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in candidate)
                    if new_height >= old_height - .5:
                        continue
                    dx, dy = _cog_deviation(candidate, deck)
                    # A lower upper layer may shift the longitudinal centre
                    # modestly; no large unexamined lateral imbalance.
                    if dx > baseline_deviation[0] + 75. or dy > baseline_deviation[1] + 50.:
                        continue
                    score = (
                        new_height,
                        dx + dy,
                        sum(float(r["Z_mm"])*float(r["Gewicht_kg"]) for r in candidate),
                    )
                    if best is None or score < best[0]:
                        best = (score, candidate)
                if attempts > max_tries:
                    break
            if attempts > max_tries:
                break
        if best is None:
            break
        candidate = pd.DataFrame(best[1])
        # The full, existing safety chain has veto power. No replacement of
        # the original planner and no bypass for support or physical clashes.
        if (not geometry(candidate, platform_frame).empty
                or not support_chain(candidate, platform_frame).empty
                or not physical(candidate).empty):
            break
        placements = best[1]
        moved += 1
    return placements, moved


def compact_upper_over_dynamic(
    placements_df, platforms_df, units_df, *,
    geometry, support_chain, physical, recompute_summary,
    min_support_ratio=.65,
):
    """Safely compact the upper layer of a dynamic plan, never worsen it.

    On no improvement return the full original dynamic layout unchanged.
    """
    if (placements_df is None or placements_df.empty
            or platforms_df is None or platforms_df.empty
            or units_df is None or units_df.empty):
        return placements_df, pd.DataFrame(), []
    if "Pritschenblock" not in units_df.columns:
        return placements_df, pd.DataFrame(), []
    output = placements_df.copy()
    diagnostics = []
    for _, deck in platforms_df.iterrows():
        name = str(deck["Pritsche"])
        mask = output["Pritsche"].astype(str).eq(name)
        group = output.loc[mask].copy()
        if group.empty or group["Typ"].astype(str).isin(_HELPERS).any():
            continue  # Do not relocate existing real support timbers.
        block_units = units_df[
            units_df["Pritschenblock"].astype(str).eq(name)
        ]
        if len(block_units) != len(group):
            continue
        ranks = {
            str(row["Einheit_ID"]): -int(row["Logische_Reihenfolge_im_Block"])
            for _, row in block_units.iterrows()
        }
        if set(group["Einheit_ID"].astype(str)) != set(ranks):
            continue
        real_rows = group.to_dict("records")
        height_before = max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in real_rows)
        optimized, count = _improve_one(
            real_rows, deck, ranks, geometry=geometry,
            support_chain=support_chain, physical=physical,
            min_ratio=max(.65, float(min_support_ratio)),
        )
        height_after = max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in optimized)
        if count and height_after < height_before - .5:
            result = pd.DataFrame(optimized)
            output = pd.concat((output.loc[~mask], result),
                               ignore_index=True, sort=False)
            diagnostics.append({
                "Pritsche": name, "Vorher mm": height_before,
                "Nachher mm": height_after, "Umgesetzte obere Elemente": count,
            })
    if not diagnostics:
        return placements_df, recompute_summary(placements_df, platforms_df), []
    if (not geometry(output, platforms_df).empty
            or not support_chain(output, platforms_df).empty
            or not physical(output).empty
            or sorted(output["Einheit_ID"].astype(str).tolist())
            != sorted(placements_df["Einheit_ID"].astype(str).tolist())):
        return placements_df, recompute_summary(placements_df, platforms_df), []
    return output, recompute_summary(output, platforms_df), diagnostics
