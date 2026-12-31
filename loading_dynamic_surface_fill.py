"""Development-only dynamic top-area consolidation on real free bearing surfaces.

The old passes reduced tower depth but could not fill a lower empty
rectangular bearing area when no *single move* reduced total height or short
tower count. This pass searches lower/same-height slots, accepts a strict
improvement of the upper arrangement, and treats the existing generic COG
warning threshold as a bound rather than limiting every move to +50 mm.

IMPORTANT: the generic warning threshold is not a vehicle approval.
Authoritative geometry, support, sequence and physical collisions have veto
power, and an already-warning COG may never be made worse.
"""
from __future__ import annotations

from collections import defaultdict

import pandas as pd

from loading_dynamic_upper import (
    _collision,
    _cog_deviation,
    _max_short_tower_depth,
    _order_pair_ok,
    _positions_on_surface,
    _short_on_short_links,
    _short_tower_depths,
)
from loading_hybrid_compact import _support_ratio
from loading_shelf_search import _respects_order


def _xy_overlap(a, b):
    return (
        min(float(a["X_mm"]) + float(a["Länge_mm"]),
            float(b["X_mm"]) + float(b["Länge_mm"]))
        - max(float(a["X_mm"]), float(b["X_mm"])) > .5
        and min(float(a["Y_mm"]) + float(a["Breite_mm"]),
                float(b["Y_mm"]) + float(b["Breite_mm"]))
        - max(float(a["Y_mm"]), float(b["Y_mm"])) > .5
    )


def _is_roof_piece(part, others):
    """Do not move a load that physically carries any other element."""
    top = float(part["Z_mm"]) + float(part["Höhe_mm"])
    return not any(
        abs(float(other["Z_mm"]) - top) < .2
        and _xy_overlap(part, other)
        for other in others
    )


def _interval_union_length(intervals):
    intervals = sorted((float(a), float(b)) for a, b in intervals if b > a)
    if not intervals:
        return 0.
    left, right = intervals[0]
    total = 0.
    for a, b in intervals[1:]:
        if a > right:
            total += right - left
            left, right = a, b
        else:
            right = max(right, b)
    return total + right - left


def _short_group_gap_metric(rows, short_limit, deck):
    """Penalize X holes and unnecessarily off-center upper short rows.

    Each actual Z-plane / left-right band is assessed independently; the
    real parts count equally and no fictional 'support' is created.
    """
    mid = float(deck["Breite_mm"])/2.
    target_x = (
        float(deck["Länge_mm"])/2.
        + float(deck.get("Überhang_hinten_mm", 0.) or 0.)
    )
    groups = defaultdict(list)
    for row in rows:
        if float(row["Länge_mm"]) > short_limit+.1:
            continue
        # Only upper short layers; never incentivize moving the base.
        if float(row["Z_mm"]) < 440.:
            continue
        band = 0 if float(row["Y_mm"])+float(row["Breite_mm"])/2. < mid else 1
        groups[(round(float(row["Z_mm"]), 1),band)].append(
            (float(row["X_mm"]),
             float(row["X_mm"])+float(row["Länge_mm"]))
        )
    score=0.
    for spans in groups.values():
        lo=min(a for a,b in spans)
        hi=max(b for a,b in spans)
        holes=max(0.,(hi-lo)-_interval_union_length(spans))
        center_deviation=abs((lo+hi)/2.-target_x)
        # A 1.5m hole is much worse than being 100mm off center.
        score+=2.*holes + .2*center_deviation
    return score


def _arrangement_score(rows, short_limit, deck):
    depths=_short_tower_depths(rows,short_limit)
    # Height of each short column and count of genuinely tall elements
    # matter more than the total Z of the short parts.
    max_depth=max(depths.values(),default=0)
    tall=sum(d>=3 for d in depths.values())
    contacts=_short_on_short_links(rows,short_limit)
    weighted_z=sum(
        float(row["Z_mm"])*float(row.get("Gewicht_kg",1.))
        for row in rows if float(row["Länge_mm"]) <= short_limit+.1
    )
    return max_depth,tall,contacts,weighted_z,_short_group_gap_metric(
        rows,short_limit,deck
    )


def _cog_bounded(candidate, initial, deck):
    """Soft center preference inside existing warning limits.

    No new center warning. If an original layout already has a warning,
    neither longitudinal nor lateral absolute deviation may increase.
    This does NOT replace a real transport axle-load check.
    """
    cx,cy=_cog_deviation(candidate,deck)
    bx,by=initial
    limit_x=max(250.,float(deck["Länge_mm"])*.1)
    limit_y=max(100.,float(deck["Breite_mm"])*.1)
    return (
        cx <= max(bx,limit_x)+.001
        and cy <= max(by,limit_y)+.001
    )


def fill_lower_and_side_rectangles(
    rows, deck, ranks, *, geometry, support_chain, physical,
    min_ratio=.65, max_moves=6, max_proposals_per_part=280,
    locked_ids=(),
):
    """Try legitimate free rectangles for upper leaf parts (both lanes).

    Does not raise a part, change trailer/trip membership, alter long
    carriers, shift the two bottom layers, or bypass any safety validator.
    Returns the original geometry unchanged when no verified improvement.
    """
    if not rows or len(rows)<4:
        return rows,0
    if any(str(r.get("Typ"))!="Bauteil" for r in rows):
        return rows,0
    if float(deck.get("Einlage_allgemein_mm",0.) or 0.)>.01:
        return rows,0
    current=[dict(r) for r in rows]
    locked_ids={str(uid) for uid in locked_ids}
    shortest=min(float(r["Länge_mm"]) for r in current)
    longest=max(float(r["Länge_mm"]) for r in current)
    if longest<=shortest*1.4:
        return rows,0
    short_limit=shortest*1.7
    base=float(deck.get("Kantholz_erste_Lage_mm",0.) or 0.)
    min_height=min(float(r["Höhe_mm"]) for r in current)
    fixed_below=base+min_height
    deck_width=float(deck["Breite_mm"])
    deck_end=(
        float(deck["Länge_mm"])
        +float(deck.get("Überhang_hinten_mm",0.) or 0.)
        +float(deck.get("Überhang_vorne_mm",0.) or 0.)
    )
    start_deviation=_cog_deviation(current,deck)
    start_height=max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in current)
    bearing_floor=max(float(min_ratio),.65,min(
        _support_ratio(current,r,deck,base) for r in current
    ))
    platform_df=pd.DataFrame([deck])
    moved_ids=[]
    for _ in range(max_moves):
        old_score=_arrangement_score(current,short_limit,deck)
        eligible=sorted(
            (
                r for r in current
                if float(r["Länge_mm"])<=short_limit+.1
                and float(r["Z_mm"])>fixed_below+.1
                and str(r["Einheit_ID"]) not in locked_ids
            ),
            key=lambda r: (
                -_short_tower_depths(current,short_limit).get(
                    str(r["Einheit_ID"]),0
                ),
                -float(r["Z_mm"]),
                -int(ranks.get(str(r["Einheit_ID"]),0)),
            ),
        )
        possible=[]
        for item in eligible:
            others=[r for r in current if r["Einheit_ID"]!=item["Einheit_ID"]]
            if not _is_roof_piece(item,others):
                continue
            old_z=float(item["Z_mm"])
            h=float(item["Höhe_mm"])
            checked=set()
            attempts=0
            support_surfaces=sorted(
                (
                    r for r in others
                    if float(r["Z_mm"])+float(r["Höhe_mm"]) <= old_z+.1
                ),
                key=lambda r: (
                    float(r["Z_mm"])+float(r["Höhe_mm"]),
                    -float(r["Länge_mm"])*float(r["Breite_mm"]),
                ),
            )
            for support in support_surfaces:
                z=round(float(support["Z_mm"])+float(support["Höhe_mm"]),1)
                if z < fixed_below-.1 or z>old_z+.1:
                    continue
                for x,y in _positions_on_surface(
                    item,support,others,deck_width,deck_end
                ):
                    key=(x,y,z)
                    if key in checked:
                        continue
                    checked.add(key)
                    attempts+=1
                    if attempts>max_proposals_per_part:
                        break
                    if (
                        abs(x-float(item["X_mm"]))<.1
                        and abs(y-float(item["Y_mm"]))<.1
                        and abs(z-old_z)<.1
                    ):
                        continue
                    proposed=dict(item,X_mm=x,Y_mm=y,Z_mm=z)
                    if any(_collision(proposed,r) for r in others):
                        continue
                    if not _order_pair_ok(proposed,others,ranks):
                        continue
                    if _support_ratio(others,proposed,deck,base)+1e-6 < bearing_floor:
                        continue
                    candidate=others+[proposed]
                    if not _cog_bounded(
                        candidate,start_deviation,deck
                    ):
                        continue
                    new_score=_arrangement_score(candidate,short_limit,deck)
                    if new_score>=old_score:
                        continue
                    if max(
                        float(r["Z_mm"])+float(r["Höhe_mm"]) for r in candidate
                    ) > start_height+.1:
                        continue
                    # A roof piece has no children to lose support; this
                    # additionally checks the whole stack before handoff.
                    if any(
                        _support_ratio(candidate,r,deck,base)+1e-6
                        < bearing_floor for r in candidate
                    ):
                        continue
                    possible.append((new_score,candidate))
                if attempts>max_proposals_per_part:
                    break
        if not possible:
            break
        # Test best candidate(s) with the official validators before any
        # mutation. A geometrically appealing box might still be invalid.
        chosen=None
        for _,candidate in sorted(possible,key=lambda t:t[0])[:30]:
            df=pd.DataFrame(candidate)
            if (
                _respects_order(df,ranks)
                and geometry(df,platform_df).empty
                and support_chain(df,platform_df).empty
                and physical(df).empty
            ):
                chosen=candidate
                break
        if chosen is None:
            break
        old_pos={str(r["Einheit_ID"]):(
            float(r["X_mm"]),float(r["Y_mm"]),float(r["Z_mm"])
        ) for r in current}
        for r in chosen:
            uid=str(r["Einheit_ID"])
            if old_pos[uid]!=(
                float(r["X_mm"]),float(r["Y_mm"]),float(r["Z_mm"])
            ) and uid not in moved_ids:
                moved_ids.append(uid)
        current=chosen
    return (current,len(moved_ids)) if moved_ids else (rows,0)

def slide_contiguous_upper_short_rows(
    rows, deck, ranks, *, geometry, support_chain, physical,
    min_ratio=.65, max_rounds=3, max_trials=100,
):
    """Shift an entire contiguous top row onto otherwise unused bearing.

    A single upper element can move into the gap but merely leaves the
    *same-size* gap behind. The meaningful improvement is a simultaneous
    translation of the whole top row. The move is applied atomically
    and checked against every original geometry, support and order veto.
    """
    if not rows or len(rows) < 4:
        return rows, 0
    if any(str(r.get("Typ")) != "Bauteil" for r in rows):
        return rows, 0
    if float(deck.get("Einlage_allgemein_mm", 0.) or 0.) > .01:
        return rows, 0
    current = [dict(r) for r in rows]
    shortest = min(float(r["Länge_mm"]) for r in current)
    longest = max(float(r["Länge_mm"]) for r in current)
    if longest <= shortest * 1.4:
        return rows, 0
    short_limit = shortest * 1.7
    base = float(deck.get("Kantholz_erste_Lage_mm", 0.) or 0.)
    base_cutoff = base + min(float(r["Höhe_mm"]) for r in current)
    min_ratio = max(float(min_ratio), .65, min(
        _support_ratio(current, row, deck, base) for row in current
    ))
    deck_width = float(deck["Breite_mm"])
    deck_end = (
        float(deck["Länge_mm"])
        + float(deck.get("Überhang_hinten_mm", 0.) or 0.)
        + float(deck.get("Überhang_vorne_mm", 0.) or 0.)
    )
    original_height = max(
        float(r["Z_mm"]) + float(r["Höhe_mm"]) for r in current
    )
    original_cog = _cog_deviation(current, deck)
    frame = pd.DataFrame([deck])
    moved_ids = set()

    for _ in range(max_rounds):
        groups = defaultdict(list)
        for item in current:
            if (float(item["Länge_mm"]) > short_limit+.01
                    or float(item["Z_mm"]) <= base_cutoff+.1):
                continue
            # Only a top surface without dependent items may move.
            others = [r for r in current if r["Einheit_ID"] != item["Einheit_ID"]]
            if not _is_roof_piece(item, others):
                continue
            key = (
                round(float(item["Z_mm"]),1),
                round(float(item["Y_mm"]),1),
                round(float(item["Breite_mm"]),1),
                round(float(item["Höhe_mm"]),1),
            )
            groups[key].append(item)

        old_score = _arrangement_score(current, short_limit, deck)
        all_candidates = []
        trials = 0
        for parts in groups.values():
            # Distinct adjacent, actual transport pieces form a movable
            # row. A gap splits it into independent contiguous segments.
            sorted_parts = sorted(parts, key=lambda r: float(r["X_mm"]))
            runs = []
            run = []
            for part in sorted_parts:
                if run and abs(
                    float(part["X_mm"]) -
                    (float(run[-1]["X_mm"]) + float(run[-1]["Länge_mm"]))
                ) > 1.:
                    runs.append(run)
                    run = []
                run.append(part)
            if run:
                runs.append(run)
            for segment in runs:
                if len(segment) < 2:
                    continue
                x0 = float(segment[0]["X_mm"])
                x1 = float(segment[-1]["X_mm"]) + float(segment[-1]["Länge_mm"])
                z0 = float(segment[0]["Z_mm"])
                segment_ids = {str(p["Einheit_ID"]) for p in segment}
                others = [
                    r for r in current
                    if str(r["Einheit_ID"]) not in segment_ids
                ]
                # At the same Z the real supporting surfaces determine
                # horizontal anchors, e.g. x2100 instead of x3600.
                supporting = [
                    r for r in others
                    if abs(float(r["Z_mm"]) + float(r["Höhe_mm"]) - z0) < .2
                ]
                shifts = set()
                for lower in supporting:
                    lowx = float(lower["X_mm"])
                    highx = lowx + float(lower["Länge_mm"])
                    shifts.add(round(lowx-x0,1))
                    shifts.add(round(highx-x1,1))
                # Adjacent unit shifts are useful when supports are
                # continuous, not only when they start at the same X.
                for item in segment:
                    shifts.add(round(-float(item["Länge_mm"]),1))
                    shifts.add(round(float(item["Länge_mm"]),1))
                for dx in sorted(shifts):
                    if abs(dx) < .1 or x0+dx < -.01 or x1+dx > deck_end+.01:
                        continue
                    if trials >= max_trials:
                        break
                    trials += 1
                    proposed = [
                        dict(p, X_mm=round(float(p["X_mm"])+dx,1))
                        for p in segment
                    ]
                    if any(
                        _collision(p, other)
                        for p in proposed for other in others
                    ):
                        continue
                    if any(
                        not _order_pair_ok(p, others, ranks)
                        for p in proposed
                    ):
                        continue
                    trial = others + proposed
                    if not _cog_bounded(trial,original_cog,deck):
                        continue
                    if max(
                        float(r["Z_mm"])+float(r["Höhe_mm"]) for r in trial
                    ) > original_height+.1:
                        continue
                    if any(
                        _support_ratio(trial,r,deck,base)+1e-6 < min_ratio
                        for r in trial
                    ):
                        continue
                    score = _arrangement_score(trial,short_limit,deck)
                    if score >= old_score:
                        continue
                    df = pd.DataFrame(trial)
                    if (
                        not _respects_order(df,ranks)
                        or not geometry(df,frame).empty
                        or not support_chain(df,frame).empty
                        or not physical(df).empty
                    ):
                        continue
                    all_candidates.append((score,trial,segment_ids))
        if not all_candidates:
            break
        _, best, changed = min(all_candidates, key=lambda item:item[0])
        moved_ids.update(changed)
        current = best
    return (current,len(moved_ids)) if moved_ids else (rows,0)


def lower_short_roof_parts_on_real_bearing(
    rows, deck, ranks, *, geometry, support_chain, physical,
    min_ratio=.65, max_moves=5, max_supported_candidates_per_part=550,
):
    """Prioritise lowering a top short unit onto any verified free bearer.

    A deeper, fully supported position is useful even if it introduces a
    *third* short-on-short contact while other high short towers remain:
    the former strict (max-depth, tall-count, contacts, Z) lexicographic
    score otherwise rejects such moves before considering their 720mm
    height gain. This operation never accepts a deeper-than-three new
    short-only tower, raises the plan height, or bypasses the validators.

    Search bounds count only collision-free / supported candidates, not
    thousands of visibly filled or duplicate candidate anchors.
    """
    if not rows or len(rows)<4:
        return rows,0
    if any(str(r.get("Typ")) != "Bauteil" for r in rows):
        return rows,0
    if float(deck.get("Einlage_allgemein_mm",0.) or 0.) > .01:
        return rows,0
    current=[dict(row) for row in rows]
    lengths=[float(r["Länge_mm"]) for r in current]
    if max(lengths) <= 1.4*min(lengths):
        return rows,0
    short_limit=1.7*min(lengths)
    base_z=float(deck.get("Kantholz_erste_Lage_mm",0.) or 0.)
    bottom_cutoff=base_z+min(float(r["Höhe_mm"]) for r in current)
    width=float(deck["Breite_mm"])
    max_x=(
        float(deck["Länge_mm"])
        +float(deck.get("Überhang_hinten_mm",0.) or 0.)
        +float(deck.get("Überhang_vorne_mm",0.) or 0.)
    )
    initial_height=max(float(r["Z_mm"])+float(r["Höhe_mm"]) for r in current)
    bearing_floor=max(
        .65,float(min_ratio),
        min(_support_ratio(current,r,deck,base_z) for r in current),
    )
    allowed_depth=max(3,_max_short_tower_depth(current,short_limit))
    initial_deviation=_cog_deviation(current,deck)
    frame=pd.DataFrame([deck])
    moved=set()

    for _ in range(max_moves):
        best=None
        # Highest short roofs first. Important: a short piece with a
        # dependent upper load cannot move alone.
        eligible=sorted(
            (
                r for r in current
                if float(r["Länge_mm"]) <= short_limit+.1
                and float(r["Z_mm"]) > bottom_cutoff+.1
            ),
            key=lambda r:(
                -float(r["Z_mm"]),
                -float(r.get("Gewicht_kg",0.)),
                ranks.get(str(r["Einheit_ID"]),0),
            ),
        )
        for part in eligible:
            others=[
                r for r in current if r["Einheit_ID"]!=part["Einheit_ID"]
            ]
            if not _is_roof_piece(part,others):
                continue
            old_z=float(part["Z_mm"])
            height=float(part["Höhe_mm"])
            weight=float(part.get("Gewicht_kg",0.) or 0.)
            # Prefer lower, uncovered real support planes. Do not spend
            # the search budget on thousands of occupied base positions.
            supporters=sorted(
                (
                    r for r in others
                    if (
                        float(r["Z_mm"])+float(r["Höhe_mm"]) <
                        old_z - .1
                    )
                ),
                key=lambda r:(
                    float(r["Z_mm"])+float(r["Höhe_mm"]),
                    -float(r["Länge_mm"])*float(r["Breite_mm"]),
                ),
            )
            seen=set()
            viable=0
            for bearer in supporters:
                new_z=round(
                    float(bearer["Z_mm"])+float(bearer["Höhe_mm"]),1
                )
                # Small Z changes do not justify an extra short bearer.
                if old_z-new_z < min(height/2.,90.)-.01:
                    continue
                for x,y in _positions_on_surface(
                    part,bearer,others,width,max_x
                ):
                    key=(x,y,new_z)
                    if key in seen:
                        continue
                    seen.add(key)
                    proposal=dict(part,X_mm=x,Y_mm=y,Z_mm=new_z)
                    if any(_collision(proposal,r) for r in others):
                        continue
                    support=_support_ratio(
                        others,proposal,deck,base_z
                    )
                    if support+1e-6 < bearing_floor:
                        continue
                    viable+=1
                    if viable>max_supported_candidates_per_part:
                        break
                    if not _order_pair_ok(proposal,others,ranks):
                        continue
                    trial=others+[proposal]
                    if not _cog_bounded(
                        trial,initial_deviation,deck
                    ):
                        continue
                    if _max_short_tower_depth(
                        trial,short_limit
                    )>allowed_depth:
                        continue
                    if max(
                        float(r["Z_mm"])+float(r["Höhe_mm"])
                        for r in trial
                    ) > initial_height+.1:
                        continue
                    if any(
                        _support_ratio(trial,r,deck,base_z)+1e-6
                        < bearing_floor
                        for r in trial
                    ):
                        continue
                    # Check all official validators before considering
                    # this the new accepted arrangement.
                    frame_trial=pd.DataFrame(trial)
                    if (
                        not _respects_order(frame_trial,ranks)
                        or not geometry(frame_trial,frame).empty
                        or not support_chain(frame_trial,frame).empty
                        or not physical(frame_trial).empty
                    ):
                        continue
                    gain=(old_z-new_z)*max(1.,weight)
                    dx,dy=_cog_deviation(trial,deck)
                    score=(
                        -gain,
                        _max_short_tower_depth(trial,short_limit),
                        dx+dy,
                        -support,
                    )
                    if best is None or score<best[0]:
                        best=(score,trial,str(part["Einheit_ID"]))
                if viable>max_supported_candidates_per_part:
                    break
        if best is None:
            break
        current=best[1]
        moved.add(best[2])
    return (current,len(moved)) if moved else (rows,0)
