"""Flatten dynamic loading towers by using verified free surfaces on lower parts.

Development-only postprocessing of already fully loaded blocks. The original
planner, four-zone solver and loading membership remain untouched. Each
accepted move has strictly lower Z, real >= required bearing, unchanged
lower/long items, correct retrieval order and passes all original validators.
"""
from __future__ import annotations

import random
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


def _short_on_short_links(rows, short_limit):
    """Count actual vertically touching short-short overlaps (tower links)."""
    short = [r for r in rows if float(r["Länge_mm"]) <= short_limit + .1]
    links = 0
    for above in short:
        for below in short:
            if above["Einheit_ID"] == below["Einheit_ID"]:
                continue
            if abs(float(below["Z_mm"])+float(below["Höhe_mm"])
                   -float(above["Z_mm"])) > .2:
                continue
            ax0, ax1 = float(above["X_mm"]),float(above["X_mm"])+float(above["Länge_mm"])
            bx0, bx1 = float(below["X_mm"]),float(below["X_mm"])+float(below["Länge_mm"])
            ay0, ay1 = float(above["Y_mm"]),float(above["Y_mm"])+float(above["Breite_mm"])
            by0, by1 = float(below["Y_mm"]),float(below["Y_mm"])+float(below["Breite_mm"])
            if min(ax1,bx1)-max(ax0,bx0)>1. and min(ay1,by1)-max(ay0,by0)>1.:
                links += 1
    return links


def _short_tower_depths(rows, short_limit):
    """Depth of consecutive short-on-short supports, not just contact count.

    Measured from the *physical* contact graph in the 3D arrangement.
    Long carriers restart the tower at depth 1. This distinguishes several
    spread low piles from one visually bad four-/five-high tower.
    """
    depths = {}
    for upper in sorted(rows, key=lambda row: float(row["Z_mm"])):
        uid = str(upper["Einheit_ID"])
        if float(upper["Länge_mm"]) > short_limit + .1:
            depths[uid] = 0
            continue
        supports = [
            depths.get(str(lower["Einheit_ID"]), 1)
            for lower in rows
            if lower["Einheit_ID"] != upper["Einheit_ID"]
            and float(lower["Länge_mm"]) <= short_limit + .1
            and abs(
                float(lower["Z_mm"]) + float(lower["Höhe_mm"])
                - float(upper["Z_mm"])
            ) < .2
            and (
                min(float(lower["X_mm"]) + float(lower["Länge_mm"]),
                    float(upper["X_mm"]) + float(upper["Länge_mm"]))
                - max(float(lower["X_mm"]), float(upper["X_mm"]))
            ) > 1.
            and (
                min(float(lower["Y_mm"]) + float(lower["Breite_mm"]),
                    float(upper["Y_mm"]) + float(upper["Breite_mm"]))
                - max(float(lower["Y_mm"]), float(upper["Y_mm"]))
            ) > 1.
        ]
        depths[uid] = 1 + max(supports, default=0)
    return depths


def _max_short_tower_depth(rows, short_limit):
    return max(_short_tower_depths(rows, short_limit).values(), default=0)


def _order_pair_ok(proposed, others, ranks):
    """Fast exact pairwise form of the shared mandatory retrieval-order rule."""
    pid = str(proposed["Einheit_ID"])
    pr = ranks.get(pid)
    if pr is None:
        return False
    pz = float(proposed["Z_mm"])
    ptop = pz+float(proposed["Höhe_mm"])
    px,py = float(proposed["X_mm"]),float(proposed["Y_mm"])
    pl,pw = float(proposed["Länge_mm"]),float(proposed["Breite_mm"])
    for other in others:
        if (min(px+pl,float(other["X_mm"])+float(other["Länge_mm"]))-max(px,float(other["X_mm"])) <=1.
            or min(py+pw,float(other["Y_mm"])+float(other["Breite_mm"]))-max(py,float(other["Y_mm"])) <=1.):
            continue
        orank = ranks.get(str(other["Einheit_ID"]))
        if orank is None:
            return False
        oz = float(other["Z_mm"])
        otop = oz+float(other["Höhe_mm"])
        if otop <= pz + .1 and orank > pr:
            return False
        if ptop <= oz + .1 and pr > orank:
            return False
    return True


def _balance_upper_group(rows, mobile_ids, deck, ranks, *,
                         short_limit, min_ratio, base_z,
                         original_deviation, max_height, max_moves=4):
    """Move a few short upper pieces within their real supporting surfaces.

    A group layout that is flatter but shifts its center too far is not
    acceptable. This optional pass reduces that shift without creating any
    new short-on-short tower links or raising the overall height.
    """
    # These are only the EXISTING generic COG warning lines, not
    # vehicle certification. Within them, compact layering takes priority.
    allowed_x=max(original_deviation[0],250.,float(deck["Länge_mm"])*.10)
    allowed_y=max(original_deviation[1],100.,float(deck["Breite_mm"])*.10)
    placed=[dict(r) for r in rows]
    width=float(deck["Breite_mm"])
    end=(float(deck["Länge_mm"])
         +float(deck.get("Überhang_hinten_mm",0.) or 0.)
         +float(deck.get("Überhang_vorne_mm",0.) or 0.))
    for _ in range(max_moves):
        old_dx,old_dy=_cog_deviation(placed,deck)
        old_cost=max(0.,old_dx-allowed_x)+max(0.,old_dy-allowed_y)
        if old_cost<=.1:
            break
        before_links=_short_on_short_links(placed,short_limit)
        best=None
        for item in placed:
            if str(item["Einheit_ID"]) not in mobile_ids:
                continue
            others=[r for r in placed if r["Einheit_ID"]!=item["Einheit_ID"]]
            tested=set()
            trials=0
            surfaces=sorted(
                others,
                key=lambda r:(
                    float(r["Z_mm"])+float(r["Höhe_mm"]),
                    -float(r["Länge_mm"])*float(r["Breite_mm"]),
                ),
            )
            for supporter in surfaces:
                z=round(float(supporter["Z_mm"])+float(supporter["Höhe_mm"]),1)
                if z>float(item["Z_mm"])+.1:
                    continue
                for x,y in _positions_on_surface(item,supporter,others,width,end):
                    key=(x,y,z)
                    if key in tested:
                        continue
                    tested.add(key)
                    trials+=1
                    if trials>700:
                        break
                    if (abs(x-float(item["X_mm"]))<.1
                            and abs(y-float(item["Y_mm"]))<.1
                            and abs(z-float(item["Z_mm"]))<.1):
                        continue
                    candidate_part=dict(item,X_mm=x,Y_mm=y,Z_mm=z)
                    if (z+float(item["Höhe_mm"])>max_height+.1
                            or any(_collision(candidate_part,r) for r in others)
                            or not _order_pair_ok(candidate_part,others,ranks)
                            or _support_ratio(others,candidate_part,deck,base_z)+1e-6<min_ratio):
                        continue
                    candidate=others+[candidate_part]
                    if _short_on_short_links(candidate,short_limit)>before_links:
                        continue
                    if any(_support_ratio(candidate,r,deck,base_z)+1e-6<min_ratio
                           for r in candidate):
                        continue
                    dx,dy=_cog_deviation(candidate,deck)
                    new_cost=max(0.,dx-allowed_x)+max(0.,dy-allowed_y)
                    if new_cost>=old_cost-.1:
                        continue
                    score=(new_cost,dx+dy,
                           _short_on_short_links(candidate,short_limit))
                    if best is None or score<best[0]:
                        best=(score,candidate)
                if trials>700:
                    break
        if best is None:
            break
        placed=best[1]
    return placed


def _rebuild_upper_layer(rows, deck, ranks, *, geometry, support_chain,
                         physical, min_ratio, max_attempts=450, extra_area_search=False):
    """Rebuild ALL movable short upper pieces in bottom-to-top load order.

    This is a single transaction, not a series of locally accepted edits:
    original short towers are removed, each part is repacked on existing
    long supports / a partly built broad layer, and then the entire new
    plan must pass all original independent safety checks.
    """
    if not rows or len(rows)<4 or any(str(r["Typ"]) != "Bauteil" for r in rows):
        return rows, 0
    if float(deck.get("Einlage_allgemein_mm",0.) or 0.)>.01:
        return rows, 0
    base_z = float(deck.get("Kantholz_erste_Lage_mm",0.) or 0.)
    min_length = min(float(r["Länge_mm"]) for r in rows)
    max_length = max(float(r["Länge_mm"]) for r in rows)
    if max_length <= 1.4*min_length:
        return rows, 0
    short_limit=1.7*min_length
    # Two lowest real transport layers (base Z and first full layer) are
    # fixed. A *short* element in the third layer may be shifted WITH all
    # the upper pieces above it. Previously that short bearing element was
    # frozen, leaving an unavoidable four-high tower beside the long deck.
    low_cutoff=base_z+min(float(r["Höhe_mm"]) for r in rows)
    mobile_ids={
        str(r["Einheit_ID"]) for r in rows
        if float(r["Länge_mm"])<=short_limit+.01
        and float(r["Z_mm"])>low_cutoff+.1
    }
    if len(mobile_ids)<3:
        return rows, 0
    # Do not move a short load that directly carries a long/fixed load.
    while True:
        fixed=[r for r in rows if str(r["Einheit_ID"]) not in mobile_ids]
        remove=set()
        for unit in rows:
            uid=str(unit["Einheit_ID"])
            if uid not in mobile_ids:
                continue
            utop=float(unit["Z_mm"])+float(unit["Höhe_mm"])
            for fixed_part in fixed:
                if abs(utop-float(fixed_part["Z_mm"])) >.2:
                    continue
                ax,ay=float(unit["X_mm"]),float(unit["Y_mm"])
                bx,by=float(fixed_part["X_mm"]),float(fixed_part["Y_mm"])
                if (min(ax+float(unit["Länge_mm"]),bx+float(fixed_part["Länge_mm"]))-max(ax,bx)>1.
                    and min(ay+float(unit["Breite_mm"]),by+float(fixed_part["Breite_mm"]))-max(ay,by)>1.):
                    remove.add(uid)
                    break
        if not remove:
            break
        mobile_ids-=remove
    if len(mobile_ids)<3:
        return rows, 0
    original=[dict(r) for r in rows]
    fixed=[dict(r) for r in original if str(r["Einheit_ID"]) not in mobile_ids]
    mobile=sorted(
        (dict(r) for r in original if str(r["Einheit_ID"]) in mobile_ids),
        key=lambda r:(ranks[str(r["Einheit_ID"])],-float(r["Länge_mm"])),
    )
    deck_width=float(deck["Breite_mm"])
    deck_end=(float(deck["Länge_mm"])
              +float(deck.get("Überhang_hinten_mm",0.) or 0.)
              +float(deck.get("Überhang_vorne_mm",0.) or 0.))
    before_height=max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in original)
    before_links=_short_on_short_links(original,short_limit)
    before_depth=_max_short_tower_depth(original,short_limit)
    initial_min=min(_support_ratio(original,r,deck,base_z) for r in original)
    required=max(.65,float(min_ratio),initial_min)
    original_cog=_cog_deviation(original,deck)
    warning_cog_x=max(original_cog[0],250.,float(deck["Länge_mm"])*.10)
    warning_cog_y=max(original_cog[1],100.,float(deck["Breite_mm"])*.10)
    frame=pd.DataFrame([deck])
    best_full=None

    # The old ranks-first greedy traversal tended to freeze the deep
    # side tower before using the long broad bearing on the opposite side.
    # Evaluate the WHOLE movable group also in a different deterministic
    # order, reserving room for short pieces from both sides. No result is
    # committed until all ranks and supports are checked as one transaction.
    pivot = max(1, int(max(-ranks[str(r["Einheit_ID"])] for r in mobile) * .9))
    priority_mobile = sorted(
        mobile, key=lambda r: (
            abs(-ranks[str(r["Einheit_ID"])] - pivot),
            ranks[str(r["Einheit_ID"])],
        ),
    )
    runs = [
        (strategy, mobile)
        for strategy in ("spread", "spread_right", "low", "balanced")
    ]
    runs.extend((
        ("depth_spread", priority_mobile),
        ("depth_right", priority_mobile),
        # Re-plan the whole short top group across both width lanes,
        # favoring bearing planes and contiguous X rows over a
        # mathematically exact center of gravity.
        ("area_flat", mobile),
        ("area_flat_right", priority_mobile),
    ))
    if extra_area_search:
        runs.extend((strategy, priority_mobile) for strategy in (
            "spread_left", "spread_back", "min_tower"
        ))
    for strategy, ordered_mobile in runs:
        rng = random.Random(0)
        placed=[dict(r) for r in fixed]
        successful=True
        for part in ordered_mobile:
            length=float(part["Länge_mm"])
            width=float(part["Breite_mm"])
            h=float(part["Höhe_mm"])
            choices=[]
            inspected=set()
            tries=0
            supporting_depths = _short_tower_depths(placed, short_limit)
            # Completely occupied bearing planes must not consume the
            # entire search budget. With stacked 3.6m / 8m elements,
            # the first ten long surfaces are often 100% covered by
            # the next fixed long element. Only scan genuinely exposed
            # rectangles (partially exposed supports remain candidates).
            exposed = [
                r for r in placed
                if not any(
                    abs(
                        float(o["Z_mm"]) -
                        (float(r["Z_mm"])+float(r["Höhe_mm"]))
                    ) < .2
                    and float(o["X_mm"]) <= float(r["X_mm"]) + .1
                    and float(o["Y_mm"]) <= float(r["Y_mm"]) + .1
                    and float(o["X_mm"])+float(o["Länge_mm"]) >= (
                        float(r["X_mm"])+float(r["Länge_mm"])-.1
                    )
                    and float(o["Y_mm"])+float(o["Breite_mm"]) >= (
                        float(r["Y_mm"])+float(r["Breite_mm"])-.1
                    )
                    for o in placed if o["Einheit_ID"] != r["Einheit_ID"]
                )
            ]
            candidate_surfaces=sorted(
                exposed,
                key=lambda r:(
                    0 if float(r["Länge_mm"])>short_limit else 1,
                    float(r["Z_mm"])+float(r["Höhe_mm"]),
                    -float(r["Länge_mm"])*float(r["Breite_mm"]),
                ),
            )
            for supporter in candidate_surfaces:
                z=round(float(supporter["Z_mm"])+float(supporter["Höhe_mm"]),1)
                if z+h>before_height+.1:
                    continue
                for x,y in _positions_on_surface(
                    part,supporter,placed,deck_width,deck_end
                ):
                    key=(x,y,z)
                    if key in inspected:
                        continue
                    inspected.add(key)
                    tries+=1
                    if tries>max_attempts:
                        break
                    proposed=dict(part,X_mm=x,Y_mm=y,Z_mm=z)
                    if any(_collision(proposed,other) for other in placed):
                        continue
                    if not _order_pair_ok(proposed,placed,ranks):
                        continue
                    if _support_ratio(placed,proposed,deck,base_z)+1e-6<required:
                        continue
                    short_bearing=sum(
                        1 for r in placed
                        if float(r["Länge_mm"])<=short_limit
                        and abs(float(r["Z_mm"])+float(r["Höhe_mm"])-z)<.2
                        and (min(x+length,float(r["X_mm"])+float(r["Länge_mm"]))-max(x,float(r["X_mm"]))>1.)
                        and (min(y+width,float(r["Y_mm"])+float(r["Breite_mm"]))-max(y,float(r["Y_mm"]))>1.)
                    )
                    # Whole-layer selection: first use a real long carrier,
                    # then the lowest feasible support plane and free
                    # adjacent X intervals, instead of always the same tower.
                    if strategy in (
                        "depth_spread","depth_right","area_flat","area_flat_right"
                    ):
                        lower_short_depth = max((
                            supporting_depths.get(str(r["Einheit_ID"]), 1)
                            for r in placed
                            if float(r["Länge_mm"]) <= short_limit + .1
                            and abs(float(r["Z_mm"])+float(r["Höhe_mm"])-z)<.2
                            and (min(x+length,float(r["X_mm"])+float(r["Länge_mm"]))-max(x,float(r["X_mm"]))>1.)
                            and (min(y+width,float(r["Y_mm"])+float(r["Breite_mm"]))-max(y,float(r["Y_mm"]))>1.)
                        ), default=0)
                        # Minimize the tallest short tower first; fill
                        # unused physical surfaces across BOTH sides.
                        # The deterministic seed only breaks genuine ties.
                        if strategy in ("area_flat","area_flat_right"):
                            # Contiguous 1.5m slots on the same bearing
                            # level get priority; then choose the lowest
                            # layer with a shallow supporting tower.
                            x_edge_cost = min(
                                abs(x-(float(r["X_mm"])+float(r["Länge_mm"])))
                                for r in placed
                                if abs(float(r["Z_mm"])-z)<.2
                            ) if any(abs(float(r["Z_mm"])-z)<.2 for r in placed) else 0.
                            score=(
                                lower_short_depth+1,z,short_bearing,
                                x_edge_cost,
                                -x if strategy=="area_flat_right" else x,
                            )
                        else:
                            score=(lower_short_depth+1, short_bearing, z,
                                   -x if strategy == "depth_right" else rng.random())
                    elif strategy=="spread_right":
                        score=(short_bearing,z,-x,abs((y+width/2.)-deck_width/2.))
                    elif strategy=="spread_left":
                        score=(short_bearing,z,y,x)
                    elif strategy=="spread_back":
                        score=(short_bearing,z,-y,-x)
                    elif strategy=="min_tower":
                        score=(short_bearing,z,abs(y+width/2.-deck_width/2.),abs(x+length/2.-deck_end/2.))
                    elif strategy=="balanced":
                        score=(short_bearing,z,abs(x+length/2.-deck_end/2.),abs(y+width/2.-deck_width/2.))
                    elif strategy=="low":
                        score=(z,short_bearing,x,abs((y+width/2.)-deck_width/2.))
                    else:
                        score=(short_bearing,z,x,abs((y+width/2.)-deck_width/2.))
                    choices.append((score,proposed))
                if tries>max_attempts:
                    break
            if not choices:
                successful=False
                break
            placed.append(min(choices,key=lambda item:item[0])[1])
        if not successful or len(placed)!=len(original):
            continue
        new_height=max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in placed)
        new_links=_short_on_short_links(placed,short_limit)
        new_depth=_max_short_tower_depth(placed,short_limit)
        if (new_height>before_height+.1
                or (new_depth>=before_depth and
                    new_links>=before_links and new_height>=before_height-.5)):
            continue
        dx,dy=_cog_deviation(placed,deck)
        if dx>warning_cog_x or dy>warning_cog_y:
            # The existing center warning thresholds are the upper search
            # bound; a tiny 50mm departure may not block a better stack.
            placed=_balance_upper_group(
                placed,mobile_ids,deck,ranks,
                short_limit=short_limit,min_ratio=required,base_z=base_z,
                original_deviation=original_cog,max_height=before_height,
            )
            dx,dy=_cog_deviation(placed,deck)
            if dx>warning_cog_x or dy>warning_cog_y:
                continue
        new_height=max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in placed)
        new_links=_short_on_short_links(placed,short_limit)
        if any(_support_ratio(placed,r,deck,base_z)+1e-6<required
               for r in placed):
            continue
        full=pd.DataFrame(placed)
        if (not _respects_order(full,ranks)
                or not geometry(full,frame).empty
                or not support_chain(full,frame).empty
                or not physical(full).empty):
            continue
        # Bei aktivierter Flächensuche zählt die Reduktion von
        # Kurzbauteil-Türmen vor dem letzten Höhenmillimeter. Höher
        # als der sichere Ausgangsplan darf das Ergebnis nie werden.
        from loading_dynamic_surface_fill import _short_group_gap_metric
        gap_metric=_short_group_gap_metric(placed,short_limit,deck)
        score=(new_depth,new_height,new_links,gap_metric,dx+dy)
        if best_full is None or score<best_full[0]:
            best_full=(score,placed)
    return (best_full[1],len(mobile)) if best_full else (rows,0)


def _fill_free_top_surfaces_across_lanes(
    rows, deck, ranks, *, geometry, support_chain, physical,
    min_ratio, reference_rows=None, max_moves=6,
):
    """Move upper short units sideways onto unused real supports at SAME Z.

    The previous postprocessor accepted only a lower Z. A high short tower
    could therefore remain on the right while equal-height, fully supported
    positions were empty on the left. This stage checks both physical lanes,
    never raises an element, and only accepts a strict reduction in the
    tallest short-on-short tower after all original safety checks.
    """
    if not rows or len(rows) < 4:
        return rows, 0
    if any(str(r.get("Typ")) != "Bauteil" for r in rows):
        return rows, 0
    if float(deck.get("Einlage_allgemein_mm", 0.) or 0.) > .01:
        return rows, 0
    current = [dict(r) for r in rows]
    reference = [dict(r) for r in (reference_rows or rows)]
    shortest = min(float(r["Länge_mm"]) for r in current)
    longest = max(float(r["Länge_mm"]) for r in current)
    if longest <= shortest * 1.4:
        return rows, 0
    limit = 1.7 * shortest
    base_z = float(deck.get("Kantholz_erste_Lage_mm", 0.) or 0.)
    low_cutoff = base_z + min(float(r["Höhe_mm"]) for r in current)
    width = float(deck["Breite_mm"])
    end_x = (
        float(deck["Länge_mm"])
        + float(deck.get("Überhang_hinten_mm", 0.) or 0.)
        + float(deck.get("Überhang_vorne_mm", 0.) or 0.)
    )
    # Each stage must be judged against the most recently accepted,
    # fully validated layout. Referencing the pre-compaction 2240-mm
    # layout blocks a harmless sideways fill after 1700-mm compaction.
    # At the same time, never cross the unchanged warning limits of the
    # platform (10% of physical deck size, or 100/250 mm respectively).
    # This is a conservative search acceptance rule, NOT a transport proof.
    reference_deviation = _cog_deviation(current, deck)
    warning_limit_x = max(250., float(deck["Länge_mm"])*.10)
    warning_limit_y = max(100., width*.10)
    allowed_cog_x = min(
        reference_deviation[0] + 75.,
        max(reference_deviation[0], warning_limit_x),
    )
    allowed_cog_y = min(
        reference_deviation[1] + 50.,
        max(reference_deviation[1], warning_limit_y),
    )
    required = max(
        .65, float(min_ratio),
        min(_support_ratio(reference, r, deck, base_z) for r in reference),
    )
    deck_frame = pd.DataFrame([deck])
    fixed_height = max(float(r["Z_mm"]) + float(r["Höhe_mm"]) for r in current)
    moves = 0

    for _ in range(max_moves):
        old_depths = _short_tower_depths(current, limit)
        old_max_depth = max(old_depths.values(), default=0)
        old_tall_count = sum(depth >= 3 for depth in old_depths.values())
        old_severity = (old_max_depth, old_tall_count)
        if old_max_depth <= 2:
            break
        best = None
        # Start with actual high towers, not with a general height reduction.
        eligible = sorted(
            (
                r for r in current
                if float(r["Länge_mm"]) <= limit + .01
                and float(r["Z_mm"]) > low_cutoff + .1
                and old_depths.get(str(r["Einheit_ID"]), 0) >= 3
            ),
            key=lambda r: (
                -old_depths.get(str(r["Einheit_ID"]), 0),
                -float(r["Z_mm"]),
                -ranks.get(str(r["Einheit_ID"]), 0),
            ),
        )
        for part in eligible:
            others = [
                r for r in current if r["Einheit_ID"] != part["Einheit_ID"]
            ]
            z = float(part["Z_mm"])
            tested = set()
            for below in others:
                if abs(
                    float(below["Z_mm"]) + float(below["Höhe_mm"]) - z
                ) > .2:
                    continue
                # Candidate sites are allowed on either lane. Actual
                # bearing—not visual free space alone—determines validity.
                for x, y in _positions_on_surface(
                    part, below, others, width, end_x
                ):
                    key = (x, y)
                    if key in tested:
                        continue
                    tested.add(key)
                    if (
                        abs(x - float(part["X_mm"])) < .1
                        and abs(y - float(part["Y_mm"])) < .1
                    ):
                        continue
                    proposed = dict(part, X_mm=x, Y_mm=y)
                    if any(_collision(proposed, r) for r in others):
                        continue
                    if not _order_pair_ok(proposed, others, ranks):
                        continue
                    trial = others + [proposed]
                    if any(
                        _support_ratio(trial, r, deck, base_z) + 1e-6
                        < required for r in trial
                    ):
                        continue
                    deviation = _cog_deviation(trial, deck)
                    if (
                        deviation[0] > allowed_cog_x + .001
                        or deviation[1] > allowed_cog_y + .001
                    ):
                        continue
                    new_depths = _short_tower_depths(trial, limit)
                    new_depth = max(new_depths.values(), default=0)
                    # Two other three-high stacks may remain lower down:
                    # removing *one* high top tower is still a visible,
                    # worthwhile improvement, despite equal global depth.
                    new_severity = (
                        new_depth,
                        sum(depth >= 3 for depth in new_depths.values()),
                    )
                    if new_severity >= old_severity:
                        continue
                    if (
                        max(
                            float(r["Z_mm"]) + float(r["Höhe_mm"])
                            for r in trial
                        ) > fixed_height + .1
                    ):
                        continue
                    # The independent, existing order/safety validators
                    # have veto power before any change is committed.
                    df = pd.DataFrame(trial)
                    if (
                        not _respects_order(df, ranks)
                        or not geometry(df, deck_frame).empty
                        or not support_chain(df, deck_frame).empty
                        or not physical(df).empty
                    ):
                        continue
                    old_side = (
                        float(part["Y_mm"]) + float(part["Breite_mm"])/2.
                        >= width/2.
                    )
                    new_side = y + float(part["Breite_mm"])/2. >= width/2.
                    score = (
                        new_severity,
                        _short_on_short_links(trial, limit),
                        0 if old_side != new_side else 1,
                        deviation[0] + deviation[1],
                    )
                    if best is None or score < best[0]:
                        best = (score, trial)
        if best is None:
            break
        current = best[1]
        moves += 1
    return (current, moves) if moves else (rows, 0)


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
    extra_area_search=False,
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
        # Full upper-group reconstruction is a SEPARATE complete candidate.
        # Compare it to the existing proven dynamic postprocessor, not only
        # to the raw starting arrangement. A broader search may be worse
        # for another object, and must NEVER replace a better old plan.
        from loading_dynamic_layerwise import rebuild_short_upper_layers
        layered,layer_count,layer_stats=rebuild_short_upper_layers(
            original_rows,deck,ranks,
            geometry=geometry,support_chain=support_chain,
            physical=physical,
            min_ratio=max(.65,float(min_support_ratio)),
        )
        # First jointly rearrange all movable short members. Keep the
        # conservative former single-piece procedure as a tested fallback.
        group_rows, group_moves = _rebuild_upper_layer(
            original_rows, deck, ranks,
            geometry=geometry, support_chain=support_chain, physical=physical,
            min_ratio=max(.65, float(min_support_ratio)),
            extra_area_search=bool(extra_area_search),
        )
        greedy_rows, greedy_moves = _move_upper_items(
            original_rows, deck, ranks,
            geometry=geometry, support_chain=support_chain, physical=physical,
            min_ratio=max(.65, float(min_support_ratio)),
        )
        min_length = min(float(r["Länge_mm"]) for r in original_rows)
        short_limit = 1.7 * min_length
        original_height = max(
            float(r["Z_mm"])+float(r["Höhe_mm"]) for r in original_rows
        )
        original_links = _short_on_short_links(original_rows, short_limit)
        original_depth = _max_short_tower_depth(original_rows, short_limit)
        from loading_dynamic_surface_fill import _short_group_gap_metric
        original_gap=_short_group_gap_metric(original_rows,short_limit,deck)
        choices = [(original_rows, 0)]
        for rows_candidate, count in (
            (group_rows, group_moves), (greedy_rows, greedy_moves)
        ):
            if count <= 0:
                continue
            height_candidate = max(
                float(r["Z_mm"])+float(r["Höhe_mm"]) for r in rows_candidate
            )
            links_candidate = _short_on_short_links(rows_candidate, short_limit)
            depth_candidate = _max_short_tower_depth(rows_candidate, short_limit)
            gap_candidate = _short_group_gap_metric(
                rows_candidate,short_limit,deck
            )
            if (height_candidate <= original_height + .1
                    and depth_candidate <= original_depth
                    and (
                        height_candidate < original_height - .5
                        or depth_candidate < original_depth
                        or links_candidate < original_links
                        or (links_candidate <= original_links
                            and gap_candidate + 1. < original_gap)
                    )):
                choices.append((rows_candidate, count))
        improved, moves = min(
            choices,
            key=lambda c: (
                _max_short_tower_depth(c[0], short_limit),
                max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in c[0]),
                _short_on_short_links(c[0], short_limit),
                _short_group_gap_metric(c[0], short_limit,deck),
            ),
        )
        # Rebalance *on the same top plane* across left and right.
        # This fills free supports that cannot be reached by the
        # lower-Z-only repacker. Long bearers and bottom two rows stay put.
        before_lateral = {
            str(row["Einheit_ID"]):
                (float(row["X_mm"]), float(row["Y_mm"]), float(row["Z_mm"]))
            for row in improved
        }
        improved, lateral_moves = _fill_free_top_surfaces_across_lanes(
            improved, deck, ranks,
            geometry=geometry, support_chain=support_chain,
            physical=physical,
            min_ratio=max(.65, float(min_support_ratio)),
            reference_rows=improved,
        )
        # Preserve the successful side-to-side improvement while exploring
        # further valid, physically supported free rectangles below it.
        locked_ids = {
            str(row["Einheit_ID"]) for row in improved
            if before_lateral[str(row["Einheit_ID"])] != (
                float(row["X_mm"]),float(row["Y_mm"]),float(row["Z_mm"])
            )
        }
        from loading_dynamic_surface_fill import fill_lower_and_side_rectangles
        improved, surface_moves = fill_lower_and_side_rectangles(
            improved, deck, ranks,
            geometry=geometry, support_chain=support_chain,
            physical=physical, min_ratio=max(.65,float(min_support_ratio)),
            locked_ids=locked_ids,
        )
        # Unlike the previous lexicographic tower-count preference, this
        # pass may put a short roof on an existing two-short stack to
        # achieve a much lower actual Z without exceeding three short
        # elements. It runs BEFORE a collective top-row slide so that a
        # roof occupying the destination can first move out safely.
        from loading_dynamic_surface_fill import lower_short_roof_parts_on_real_bearing
        improved, lowered_roofs = lower_short_roof_parts_on_real_bearing(
            improved, deck, ranks,
            geometry=geometry, support_chain=support_chain,
            physical=physical, min_ratio=max(.65,float(min_support_ratio)),
        )
        # A whole contiguous row must move simultaneously: shifting only
        # one top short part merely moves its gap to a different X slot.
        from loading_dynamic_surface_fill import slide_contiguous_upper_short_rows
        improved, row_moves = slide_contiguous_upper_short_rows(
            improved, deck, ranks,
            geometry=geometry, support_chain=support_chain,
            physical=physical, min_ratio=max(.65,float(min_support_ratio)),
        )
        moves += lateral_moves + surface_moves + lowered_roofs + row_moves
        max_after = max(
            float(r["Z_mm"])+float(r["Höhe_mm"])
            for r in improved
        )
        use_layered=False
        if layer_count:
            layered_height=max(
                float(r["Z_mm"])+float(r["Höhe_mm"]) for r in layered
            )
            def weighted_z(items):
                total=sum(float(r["Gewicht_kg"]) for r in items)
                return sum(
                    (float(r["Z_mm"])+float(r["Höhe_mm"])/2.)
                    *float(r["Gewicht_kg"]) for r in items
                )/max(total,1.)
            if (
                layered_height < max_after-.1
                or (
                    abs(layered_height-max_after)<.1
                    and weighted_z(layered)+.5 < weighted_z(improved)
                )
            ):
                # Complete candidate has already passed the official
                # physical, geometry, bearing and unloading validators.
                improved, moves = layered, layer_count
                lateral_moves=surface_moves=lowered_roofs=row_moves=0
                max_after=layered_height
                use_layered=True
        # A full layer search on the raw dynamic draft can only lower
        # a 2240-mm plan to 1880 mm, while the legacy safe planner first
        # creates a better 1700-mm bearing structure. Rebuild the entire
        # upper group AGAIN on that accepted 1700-mm structure: this is
        # how the desired 1520-mm, left-filled arrangement becomes
        # physically reachable in the actual Streamlit workflow.
        #
        # This is a separate fully checked candidate, not an uncontrolled
        # chain of changes or a hidden second complete Fuhren search.
        if moves and not use_layered and max_after < max_before-.1:
            second_rows,second_moves,second_stats=rebuild_short_upper_layers(
                improved,deck,ranks,
                geometry=geometry,support_chain=support_chain,
                physical=physical,
                min_ratio=max(.65,float(min_support_ratio)),
            )
            if second_moves:
                second_height=max(
                    float(r["Z_mm"])+float(r["Höhe_mm"])
                    for r in second_rows
                )
                if second_height < max_after-.1:
                    improved=second_rows
                    max_after=second_height
                    layer_count=second_moves
                    layer_stats=second_stats
                    moves=second_moves
                    lateral_moves=surface_moves=lowered_roofs=row_moves=0
                    use_layered=True
        if moves:
            if max_after > max_before + .1:
                continue
            new_rows = pd.DataFrame(improved)
            output = pd.concat([output.loc[~mask], new_rows],
                               ignore_index=True, sort=False)
            shortest=min(float(r["Länge_mm"]) for r in original_rows)
            short_limit=1.7*shortest
            report.append({
                "Pritsche": pname,
                "Höhe vorher mm": round(max_before, 1),
                "Höhe nachher mm": round(max_after, 1),
                "Neu verteilte kurze Elemente": moves,
                "Lagenweise neu verteilte kurze Elemente":
                    layer_count if use_layered else 0,
                **(layer_stats if use_layered else {}),
                "Seitlich umverteilte obere Elemente": lateral_moves,
                "Freie Rechteckflächen genutzt": surface_moves,
                "Gezielt tiefer platzierte kurze Elemente": lowered_roofs,
                "Gemeinsam verschobene obere Reihen-Elemente": row_moves,
                "Zusätzliche Flächensuche": bool(extra_area_search),
                "Schwerpunkt Y vorher mm": round(
                    _cog_deviation(original_rows,deck)[1],1
                ),
                "Schwerpunkt Y nachher mm": round(
                    _cog_deviation(improved,deck)[1],1
                ),
                "Max. kurzer Turm vorher":
                    _max_short_tower_depth(original_rows,short_limit),
                "Max. kurzer Turm nachher":
                    _max_short_tower_depth(improved,short_limit),
                "Kurzbauteil-Stapelkontakte vorher":
                    _short_on_short_links(original_rows,short_limit),
                "Kurzbauteil-Stapelkontakte nachher":
                    _short_on_short_links(improved,short_limit),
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
