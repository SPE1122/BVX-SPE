"""Layer-by-layer upper short-element repacking (development mode only).

This is a *full upper-group reconstruction*, not another single-piece
correction of already built towers. Long elements and base supports are
retained; the final placement is accepted only after all authoritative
order, bearing, geometry and physical checks pass.

All dimensions, group membership and candidate positions are derived from
the actual load geometry. No customer IDs, example coordinates or
pre-recorded positions are embedded in the algorithm.
"""
from __future__ import annotations

import math
import pandas as pd

from loading_hybrid_compact import _collision, _support_ratio, _cog_deviation
from loading_shelf_search import _respects_order


def _overlap(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0)


def _order_ok(candidate, placed, ranks):
    """Exact fast pairwise equivalent of the mandatory unload-order rule."""
    cid = str(candidate["Einheit_ID"])
    cr = ranks.get(cid)
    if cr is None:
        return False
    x,y,z = (float(candidate[k]) for k in ("X_mm","Y_mm","Z_mm"))
    xe = x + float(candidate["Länge_mm"])
    ye = y + float(candidate["Breite_mm"])
    ze = z + float(candidate["Höhe_mm"])
    for other in placed:
        if (
            _overlap(x,xe,float(other["X_mm"]),
                     float(other["X_mm"])+float(other["Länge_mm"])) <= 1.
            or _overlap(y,ye,float(other["Y_mm"]),
                        float(other["Y_mm"])+float(other["Breite_mm"])) <= 1.
        ):
            continue
        oz=float(other["Z_mm"])
        oe=oz+float(other["Höhe_mm"])
        rank=ranks.get(str(other["Einheit_ID"]))
        if rank is None:
            return False
        if oe <= z+.1 and rank>cr:
            return False
        if ze <= oz+.1 and cr>rank:
            return False
    return True


def _available_positions(part, placed, deck, height_cap, *, base_z, ratio):
    """Enumerate uncovered bearing rectangles at valid physical Z planes.

    Every candidate derives from a REAL top surface. Anchors include
    adjacent 1x/2x short-element lengths so multi-piece rows can occupy
    the whole usable length, rather than accumulating in one narrow pile.
    """
    length=float(part["Länge_mm"])
    width=float(part["Breite_mm"])
    height=float(part["Höhe_mm"])
    deck_width=float(deck["Breite_mm"])
    extent=(
        float(deck["Länge_mm"])
        +float(deck.get("Überhang_hinten_mm",0.) or 0.)
        +float(deck.get("Überhang_vorne_mm",0.) or 0.)
    )
    surfaces={}
    for supporter in placed:
        z=round(
            float(supporter["Z_mm"])+float(supporter["Höhe_mm"]),1
        )
        if z+height<=height_cap+.01:
            surfaces.setdefault(z,[]).append(supporter)
    # Short candidates are tested bottom-up. A fully covered base plane is
    # rejected through collision; it does not exhaust a global trial budget.
    for z,supporters in sorted(surfaces.items()):
        xs=[]
        ys=[0., deck_width-width]
        for lower in supporters:
            x=float(lower["X_mm"])
            l=float(lower["Länge_mm"])
            y=float(lower["Y_mm"])
            w=float(lower["Breite_mm"])
            xs.extend((x,x+l-length,x+(l-length)/2.))
            ys.extend((y,y+w-width,y+(w-width)/2.))
            for k in range(-1, min(10, 2+int(l/max(length,1.)))):
                xs.append(x+k*length)
        # Real neighboring pieces at this same level provide packing
        # boundaries and exact left/right lane anchors.
        for other in placed:
            if abs(float(other["Z_mm"])-z)>.2:
                continue
            x=float(other["X_mm"])
            xx=x+float(other["Länge_mm"])
            y=float(other["Y_mm"])
            yy=y+float(other["Breite_mm"])
            xs.extend((x-length,x,xx,xx-length))
            ys.extend((y-width,y,yy,yy-width))
        # Existing lane lines are authoritative: neither 25 mm nor a
        # fixed 1250-mm lane line is hardcoded into this optimizer.
        ys.extend(float(r["Y_mm"]) for r in placed)
        xslots=sorted({
            round(x,1) for x in xs
            if x>=-.01 and x+length<=extent+.01
        })
        yslots=sorted({
            round(y,1) for y in ys
            if y>=-.01 and y+width<=deck_width+.01
        })
        for y in yslots:
            for x in xslots:
                proposed=dict(part,X_mm=x,Y_mm=y,Z_mm=z)
                if any(_collision(proposed,row) for row in placed):
                    continue
                if _support_ratio(placed,proposed,deck,base_z)+1e-6<ratio:
                    continue
                yield proposed


def _prepare_group(rows,deck,ranks):
    if (
        not rows or len(rows)<8
        or any(str(r.get("Typ"))!="Bauteil" for r in rows)
        or len({str(r["Einheit_ID"]) for r in rows}) != len(rows)
        or float(deck.get("Einlage_allgemein_mm",0.) or 0.)>.01
    ):
        return None
    shortest=min(float(r["Länge_mm"]) for r in rows)
    longest=max(float(r["Länge_mm"]) for r in rows)
    if longest<shortest*1.8:
        return None
    limit=shortest*1.7
    long=[r for r in rows if float(r["Länge_mm"])>limit]
    if not long:
        return None
    # Consider the final CONSECUTIVE all-short portion of the requested
    # unload/installation sequence: earlier shorter supports stay fixed.
    long_rank_floor=min(
        int(r["Logische_Reihenfolge_im_Block"]) for r in long
    )
    base_z=float(deck.get("Kantholz_erste_Lage_mm",0.) or 0.)
    cutoff=base_z+min(float(r["Höhe_mm"]) for r in rows)
    mobile=[
        dict(r) for r in rows
        if (
            float(r["Länge_mm"])<=limit+.1
            and int(r["Logische_Reihenfolge_im_Block"])<long_rank_floor
            and float(r["Z_mm"])>cutoff+.1
        )
    ]
    # Bound exponential search. Other objects still use the existing
    # safe dynamic mode, with its original group/side postprocessing.
    if not 6<=len(mobile)<=20:
        return None
    heights=[float(r["Höhe_mm"]) for r in mobile]
    lengths=[float(r["Länge_mm"]) for r in mobile]
    if max(heights)-min(heights)>1. or max(lengths)>min(lengths)*1.12:
        return None
    mobile_ids={str(r["Einheit_ID"]) for r in mobile}
    fixed=[dict(r) for r in rows if str(r["Einheit_ID"]) not in mobile_ids]
    mobile.sort(
        key=lambda r:(
            -int(r["Logische_Reihenfolge_im_Block"]),
            -float(r["Länge_mm"]),
        )
    )
    # No fixed piece may rely on a mobile member as its only support.
    # The final authoritative support-chain validator will also check it.
    if set(str(r["Einheit_ID"]) for r in fixed) & mobile_ids:
        return None
    return fixed,mobile,base_z


def _beam_search(fixed,mobile,deck,ranks,*,cap_height,bearing_floor,
                 width=16,max_per_parent=12):
    deck_width=float(deck["Breite_mm"])
    target_x=(
        float(deck["Länge_mm"])/2.
        +float(deck.get("Überhang_hinten_mm",0.) or 0.)
    )
    small_height=min(float(r["Höhe_mm"]) for r in mobile)
    # Beam stores (ranking_score, already_placed_mobiles, all_rows).
    beam=[(0.,[],[dict(r) for r in fixed])]
    for piece in mobile:
        all_new=[]
        for _,added,placed in beam:
            candidates=[]
            for proposed in _available_positions(
                piece,placed,deck,cap_height,
                base_z=float(deck.get("Kantholz_erste_Lage_mm",0.) or 0.),
                ratio=bearing_floor,
            ):
                if not _order_ok(proposed,placed,ranks):
                    continue
                # Keep a small diversity of X/Y support anchors, with
                # preference for *low* positions. In this project the
                # visible left lane is higher Y, but its preference is a
                # mild tie-breaker, never an unconditional exclusion.
                trial=added+[proposed]
                average_weight=(
                    sum(float(r["Gewicht_kg"]) for r in trial)/len(trial)
                )
                vertical_cost=sum(
                    float(r["Z_mm"])*float(r["Gewicht_kg"])
                    for r in trial
                ) / max(average_weight,1.)
                left_count=sum(
                    float(r["Y_mm"])+float(r["Breite_mm"])/2.
                    >= deck_width/2.
                    for r in trial
                )
                longitudinal_cost=sum(
                    abs(float(r["X_mm"])-target_x)
                    for r in trial
                )
                score=(
                    vertical_cost
                    - (small_height/3.)*left_count
                    + .004*longitudinal_cost
                )
                candidates.append((score,proposed))
            if not candidates:
                continue
            # Explore different exact positions, not repeated floating
            # copies of the same anchor.
            candidates.sort(
                key=lambda item:(
                    item[0],
                    float(item[1]["Z_mm"]),
                    float(item[1]["X_mm"]),
                )
            )
            for score,position in candidates[:max_per_parent]:
                all_new.append(
                    (score,added+[position],placed+[position])
                )
        if not all_new:
            return None
        all_new.sort(key=lambda item:item[0])
        dedup=set()
        next_beam=[]
        for entry in all_new:
            signature=tuple(
                (float(r["X_mm"]),float(r["Y_mm"]),float(r["Z_mm"]))
                for r in entry[1]
            )
            if signature in dedup:
                continue
            dedup.add(signature)
            next_beam.append(entry)
            if len(next_beam)>=width:
                break
        beam=next_beam
    return [entry[2] for entry in beam]


def rebuild_short_upper_layers(
    rows,deck,ranks,*,geometry,support_chain,physical,
    min_ratio=.65,
):
    """Full upper-part layer search with an exact safety-gated fallback.

    Returns original plan if no candidate *both* improves compactness
    and passes complete independent validation.
    """
    original=[dict(r) for r in rows]
    prepared=_prepare_group(original,deck,ranks)
    if prepared is None:
        return rows,0,{}
    fixed,mobile,base_z=prepared
    base_min=min(_support_ratio(original,r,deck,base_z) for r in original)
    bearing_floor=max(.65,float(min_ratio),base_min)
    old_height=max(
        float(r["Z_mm"])+float(r["Höhe_mm"]) for r in original
    )
    old_cog=_cog_deviation(original,deck)
    # Equal-height candidates must not turn short upper pieces into
    # taller visual towers. A lower whole-load height may still justify
    # more short support contacts, as in the user-approved 1520mm design.
    from loading_dynamic_upper import _max_short_tower_depth
    short_limit=1.7*min(float(r["Länge_mm"]) for r in original)
    old_tower_depth=_max_short_tower_depth(original,short_limit)
    old_z_cog=(
        sum((float(r["Z_mm"])+float(r["Höhe_mm"])/2.)
            *float(r["Gewicht_kg"]) for r in original)
        /sum(float(r["Gewicht_kg"]) for r in original)
    )
    limits=(
        max(old_cog[0],250.,float(deck["Länge_mm"])*.1),
        max(old_cog[1],100.,float(deck["Breite_mm"])*.1),
    )
    frames=pd.DataFrame([deck])
    # First search for a genuinely LOWER plan. Only if impossible may
    # an equal-height rearrangement improve the lower-weighted Z.
    height_step=min(float(r["Höhe_mm"]) for r in mobile)
    heights=[old_height-height_step,old_height]
    best=None
    for cap in heights:
        if cap<max(
            float(r["Z_mm"])+float(r["Höhe_mm"]) for r in fixed
        )-.1:
            continue
        candidates=_beam_search(
            fixed,mobile,deck,ranks,cap_height=cap,
            bearing_floor=bearing_floor,
        )
        if not candidates:
            continue
        for candidate in candidates:
            # True full-plan vetoes, not just 3D-looking rectangles.
            if len(candidate)!=len(original):
                continue
            if sorted(str(r["Einheit_ID"]) for r in candidate) != sorted(
                str(r["Einheit_ID"]) for r in original
            ):
                continue
            height=max(
                float(r["Z_mm"])+float(r["Höhe_mm"])
                for r in candidate
            )
            if height>old_height+.1:
                continue
            cog=_cog_deviation(candidate,deck)
            if cog[0]>limits[0]+.001 or cog[1]>limits[1]+.001:
                continue
            if any(
                _support_ratio(candidate,row,deck,base_z)+1e-6< bearing_floor
                for row in candidate
            ):
                continue
            trial_df=pd.DataFrame(candidate)
            if (
                not _respects_order(trial_df,ranks)
                or not geometry(trial_df,frames).empty
                or not support_chain(trial_df,frames).empty
                or not physical(trial_df).empty
            ):
                continue
            new_z_cog=(
                sum((float(r["Z_mm"])+float(r["Höhe_mm"])/2.)
                    *float(r["Gewicht_kg"]) for r in candidate)
                /sum(float(r["Gewicht_kg"]) for r in candidate)
            )
            if height>=old_height-.1:
                # No height gain means a higher tower is never a
                # legitimate trade-off for a slightly lower average Z.
                if _max_short_tower_depth(candidate,short_limit)>old_tower_depth:
                    continue
                if new_z_cog>=old_z_cog-.5:
                    continue
            side_before=sum(
                float(r["Y_mm"])+float(r["Breite_mm"])/2.
                >= float(deck["Breite_mm"])/2.
                for r in original
                if float(r["Länge_mm"])<=1.7*
                    min(float(u["Länge_mm"]) for u in original)
            )
            side_after=sum(
                float(r["Y_mm"])+float(r["Breite_mm"])/2.
                >= float(deck["Breite_mm"])/2.
                for r in candidate
                if float(r["Länge_mm"])<=1.7*
                    min(float(u["Länge_mm"]) for u in original)
            )
            metric=(
                height,
                new_z_cog,
                cog[0]+cog[1],
                -side_after,
            )
            if best is None or metric<best[0]:
                best=(metric,candidate,side_before,side_after)
        if best is not None:
            break
    if best is None:
        return rows,0,{}
    candidate=best[1]
    changed=sum(
        (float(old["X_mm"]),float(old["Y_mm"]),float(old["Z_mm"]))!=
        (float(new["X_mm"]),float(new["Y_mm"]),float(new["Z_mm"]))
        for old,new in zip(
            sorted(original,key=lambda r:str(r["Einheit_ID"])),
            sorted(candidate,key=lambda r:str(r["Einheit_ID"])),
        )
    )
    return candidate,changed,{
        "Lagenweise neu verteilte kurze Elemente":changed,
        "Kurze Elemente links vorher":best[2],
        "Kurze Elemente links nachher":best[3],
        "Z-Schwerpunkt vorher mm":round(old_z_cog,1),
        "Z-Schwerpunkt nachher mm":round(best[0][1],1),
    }
