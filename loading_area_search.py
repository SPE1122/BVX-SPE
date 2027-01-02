"""Bounded, additive floor-first packing without fixed tower centres."""
from __future__ import annotations

import time
import pandas as pd

from loading_diagnostics import trace_event
from loading_shelf_search import HELPERS, _respects_order

AREA_SEARCH_REVISION = "2027-01-02.6"


def _real(rows):
    return rows.loc[~rows.Typ.isin(HELPERS)]


def _metrics(rows, deck):
    real = _real(rows)
    mass = real.Gewicht_kg.clip(lower=0)
    total = float(mass.sum())
    if total <= 0:
        mass = pd.Series(1., index=real.index)
        total = float(len(real))
    back = float(deck.get("Überhang_hinten_mm", 0))
    length, width = float(deck["Länge_mm"]), float(deck["Breite_mm"])
    return {
        "x": abs(float(((real.X_mm + real.Länge_mm / 2) * mass).sum() / total) - back - length / 2),
        "y": abs(float(((real.Y_mm + real.Breite_mm / 2) * mass).sum() / total) - width / 2),
        "z": float(((real.Z_mm + real.Höhe_mm / 2) * mass).sum() / total),
        "height": float((real.Z_mm + real.Höhe_mm).max()),
        "overhang": max(0., back - real.X_mm.min()) + max(0., (real.X_mm + real.Länge_mm).max() - back - length),
    }


def _matches_placement_weights(actual, expected, *, rounded=False):
    if not rounded:
        return abs(actual.Gewicht_kg.sum()-expected.Gewicht_kg.sum()) <= .01
    # commit_place explicitly rounds each atomic unit to two decimals.
    # Match each ID's exported mass, not the sum of differently rounded units.
    source = {str(u.Einheit_ID): round(float(u.Gewicht_kg), 2)
              for _, u in expected.iterrows()}
    return all(str(u.Einheit_ID) in source and
               abs(float(u.Gewicht_kg)-source[str(u.Einheit_ID)]) <= .000001
               for _, u in actual.iterrows())


def try_area_layout(rows, deck, *, make_state, can_place, commit, validate,
                    seconds=8., clock=time.monotonic, constructing=False,
                    exact_rounded_weights=False, prefer_seeded_pairs=False):
    """Keep platform membership, atomic units and physical order unchanged.

    Every candidate is built bottom-up in reverse logical unloading order.
    New members can never be inserted underneath an earlier member. Candidate
    heights follow actual overlapping surfaces rather than a fixed tower.
    Only complete, validated, non-worsening improvements are returned.
    """
    fallback = pd.DataFrame() if constructing else rows
    real = _real(rows).copy()
    rank_col = "Logische_Reihenfolge_im_Block"
    if real.empty or rank_col not in real:
        return fallback
    ranks = pd.to_numeric(real[rank_col], errors="coerce")
    if ranks.isna().any() or ranks.duplicated().any() or real.Einheit_ID.duplicated().any():
        return fallback
    # Do not move manual/pinned placements, even if other parts are automatic.
    if ("Manuelle_Zone" in real
            and real.Manuelle_Zone.fillna("").astype(str).str.strip().ne("").any()):
        return fallback
    if ("Manuelle_Reihenfolge" in real
            and pd.to_numeric(real.Manuelle_Reihenfolge, errors="coerce").fillna(0).ne(0).any()):
        return fallback
    real[rank_col] = ranks
    units = [r for _, r in real.sort_values(rank_col, ascending=False).iterrows()]
    physical_ranks = {str(r.Einheit_ID): i for i, r in enumerate(units)}
    original = _metrics(rows, deck)
    if constructing:
        original = dict(x=float(deck["Länge_mm"]), y=float(deck["Breite_mm"]),
                        z=float(deck["Max_Höhe_mm"]), height=float(deck["Max_Höhe_mm"]),
                        overhang=float(deck.get("Überhang_hinten_mm", 0))
                        + float(deck.get("Überhang_vorne_mm", 0)))
    best, best_metrics = (pd.DataFrame() if constructing else rows), original
    deadline = clock() + seconds
    back = float(deck.get("Überhang_hinten_mm", 0))
    length, width = float(deck["Länge_mm"]), float(deck["Breite_mm"])
    end = back + length
    usable = end + float(deck.get("Überhang_vorne_mm", 0))
    attempts = 0
    # Extra deterministic two-foundation candidates for unrestricted wide
    # reallocation. Reserve the two long base elements before placing shorts.
    # No change to the existing PB/bundle or ordinary area-search candidates.
    pair_directions = []
    if (prefer_seeded_pairs and len(units) >= 4
            and all(float(u["Länge_mm"]) >= .35*length and
                    float(u["Breite_mm"]) > width/2 and str(u.Typ) == "Bauteil"
                    for u in units[:2])):
        span = sum(float(u["Länge_mm"]) for u in units[:2]) + float(make_state()["gap_length"])
        if span <= usable+.1:
            pair_directions = ["pair_front", "pair_rear", "pair_front_edge", "pair_rear_edge"]
    directions = (*pair_directions, "front", "rear", "balanced")
    for direction in directions:
        state = make_state()
        pair = direction.startswith("pair_")
        pair_centers = ()
        if pair:
            l0, l1 = (float(u["Länge_mm"]) for u in units[:2])
            gap = float(state["gap_length"])
            span = l0+l1+gap
            start = max(0., min(usable-span, back+length/2-span/2))
            if direction.endswith("_edge"):
                start = max(0., min(usable-span, end-span))
            if direction.startswith("pair_front"):
                pair_centers = (start+l1+gap+l0/2, start+l1/2)
            else:
                pair_centers = (start+l0/2, start+l0+gap+l1/2)
        placed = []
        mass_sum = mx = my = 0.
        complete = True
        for index, unit in enumerate(units):
            if clock() >= deadline:
                complete = False
                break
            l, w, h, mass = (float(unit[k]) for k in ("Länge_mm", "Breite_mm", "Höhe_mm", "Gewicht_kg"))
            gap = float(state.get("gap_length", 0))
            xs = {0., back, end-l, usable-l, back+(length-l)/2}
            ys = {0., width-w, (width-w)/2}
            for px, py, pz, pl, pw, ph, _ in placed:
                xs.update((px, px+pl-l, px+pl+gap, px-l-gap))
                ys.update((py, py+pw-w, py+pw, py-w))
            xs = sorted({round(x, 1) for x in xs if -.01 <= x <= usable-l+.01})
            ys = sorted({round(y, 1) for y in ys if -.01 <= y <= width-w+.01})
            if len(xs) > 40:
                xs = sorted(set(xs[:4] + xs[-4:] + sorted(
                    xs, key=lambda x: abs(x+l/2-back-length/2))[:32]))
            if len(ys) > 24:
                ys = sorted(set(ys[:4] + ys[-4:] + sorted(
                    ys, key=lambda y: abs(y+w/2-width/2))[:16]))
            if pair:
                lane_x = [round(c-l/2, 1) for c in pair_centers if -.01 <= c-l/2 <= usable-l+.01]
                xs = sorted(set(xs + lane_x))
                # Seed the two foundations explicitly at the same level.
                if index < 2:
                    xs = [round(pair_centers[index]-l/2, 1)]
                    ys = [round((width-w)/2, 1)]
            options = []
            for x in xs:
                if clock() >= deadline:
                    break
                for y in ys:
                    overlaps = [p for p in placed
                                if min(x+l, p[0]+p[3])-max(x, p[0]) > .1
                                and min(y+w, p[1]+p[4])-max(y, p[1]) > .1]
                    z = float(state["base_wood_height"])
                    if overlaps:
                        if not state.get("area_allow_stack", True):
                            continue
                        top = max(p[2]+p[5] for p in overlaps)
                        bundle = str(unit.Typ) == "Bund" or any(
                            p[6] == "Bund" for p in overlaps if abs(p[2]+p[5]-top) < .1)
                        z = top + float(state["layer_spacer_height"] if bundle
                                        else state["general_spacer_height"])
                    if z+h > original["height"]+.1:
                        continue
                    if (pair and index >= 2 and not overlaps and l < length*.30
                            and any(float(u["Länge_mm"]) >= length*.35 for u in units[index+1:])):
                        # Short floor pieces must not consume the longitudinal
                        # reserve needed for the remaining long ranks.
                        continue
                    overhang = max(0., back-x) + max(0., x+l-end)
                    denominator = max(.01, mass_sum+mass)
                    balance = abs((mx+mass*(x+l/2))/denominator-(back+length/2))
                    side = abs((my+mass*(y+w/2))/denominator-width/2)
                    # Lowest feasible surface first; deck coverage before
                    # overhang. Edge starts leave usable contiguous floor.
                    anchor = (abs(x-(end-l)) if direction == "front" else
                              abs(x-back) if direction == "rear" else balance)
                    # Do not chase the partial load's centre after each member.
                    # Align bearing edges; balance is judged on the complete load.
                    alignment = min((min(abs(x-p[0]), abs(x+l-p[0]-p[3]))
                                     for p in overlaps), default=0.)
                    if pair and l >= length*.35:
                        lane_offset = min(abs(x+l/2-c) for c in pair_centers)
                        score = (z, lane_offset, abs(y+w/2-width/2), alignment,
                                 overhang, x, y)
                    else:
                        score = (z, alignment, anchor+side*4, overhang, x, y)
                    options.append((score, x, y, z))
            chosen = None
            for _, x, y, z in sorted(options):
                if clock() >= deadline:
                    break
                attempts += 1
                if can_place(state, unit, x, y, z, l, w, h, mass):
                    chosen = (x, y, z)
                    break
            if chosen is None:
                complete = False
                break
            x, y, z = chosen
            commit(state, unit, x, y, z, l, w, h, int(unit.get("Drehung", 0)),
                   "Flächenorientiert / freie X-Y-Lagen")
            placed.append((x, y, z, l, w, h, str(unit.Typ)))
            mass_sum += mass
            mx += mass*(x+l/2)
            my += mass*(y+w/2)
        if not complete:
            trace_event("Flächensuche_Kandidat", Richtung=direction,
                        Pritsche=str(deck.get("Pritsche", "")),
                        Grund="Unvollständig", Geladen=len(placed))
            continue
        candidate = pd.DataFrame(state["placements"])
        actual = _real(candidate)
        if (sorted(actual.Einheit_ID.astype(str)) != sorted(real.Einheit_ID.astype(str))
                or not _matches_placement_weights(actual, real, rounded=exact_rounded_weights)
                or not _respects_order(actual, physical_ranks)):
            continue
        # Preserve trip identity and all source metadata; commit supplies the
        # geometry and newly generated supports, never stale old helper rows.
        for col in ("Fuhre_Nr", "Fuhrenoption", "Pritschenname"):
            if col in rows:
                candidate[col] = rows.iloc[0][col]
        # Translate the complete load (supports included), never individual
        # layers, to balance its final mass within the configured envelope.
        masses = actual.Gewicht_kg.clip(lower=0)
        hard_overhang = any(float(state.get(key, 0) or 0) > 0 for key in (
            "max_unsupported_length_percent", "max_unsupported_side_percent",
            "max_unsupported_length_mm", "max_unsupported_side_mm",
        ))
        if masses.sum() > 0 and not hard_overhang:
            cx = float(((actual.X_mm+actual.Länge_mm/2)*masses).sum()/masses.sum())
            dx = back+length/2-cx
            dx = min(max(dx, -float(candidate.X_mm.min())),
                     usable-float((candidate.X_mm+candidate.Länge_mm).max()))
            for fraction in ((1., .75, .5, .25) if prefer_seeded_pairs else (1.,)):
                shifted = candidate.copy()
                shifted["X_mm"] = (shifted["X_mm"] + dx*fraction).round(4)
                if validate(shifted):
                    candidate = shifted
                    break
        quality = _metrics(candidate, deck)
        nonworse = all(quality[k] <= original[k]+1. for k in ("z", "height"))
        # A virtually exact old X centre must not veto a much lower layout.
        # Permit a small centre band only for a substantial height reduction;
        # all hard support, deck, weight and collision limits remain unchanged.
        x_limit = original["x"]+1.
        if quality["height"] <= original["height"]-100. and quality["z"] < original["z"]:
            x_limit = max(x_limit, length*.02)
        nonworse = nonworse and quality["x"] <= x_limit
        nonworse = nonworse and quality["y"] <= original["y"]+1.
        score = lambda q: q["z"]*2 + q["height"] + q["x"]*2 + q["y"]*4 + q["overhang"]
        trace_event("Flächensuche_Kandidat", Richtung=direction,
                    Pritsche=str(deck.get("Pritsche", "")),
                    Qualität=quality, Vergleich_bestanden=nonworse)
        if prefer_seeded_pairs:
            # On a new exact block favour a low checked load with a good
            # resultant centre. A tall but centred tower is not inherently
            # preferable to two lower stacks within the warning-free band.
            def pair_key(q):
                return (q["x"] > max(250., length*.10), q["y"] > max(100., width*.10),
                        q["height"], q["z"], q["x"], q["y"], q["overhang"])
            better = best.empty or pair_key(quality) < pair_key(best_metrics)
        else:
            better = score(quality) < score(best_metrics)-1.
        if nonworse and better and validate(candidate):
            best, best_metrics = candidate, quality
    trace_event("Flächensuche", Pritsche=str(deck.get("Pritsche", "")),
                übernommen=not best.empty and best is not rows,
                Kapazitätsprüfung=constructing, vorher=original, nachher=best_metrics,
                Platzierungsprüfungen=attempts, Zeitbudget_erreicht=clock() >= deadline)
    return best


def pack_area_units(units, deck, **kwargs):
    """Build a whole logical prefix; seed coordinates are never a fallback plan."""
    if units.empty or units.Einheit_ID.duplicated().any():
        return pd.DataFrame()
    seed = units.copy()
    seed["X_mm"] = float(deck.get("Überhang_hinten_mm", 0))
    seed["Y_mm"] = 0.
    seed["Z_mm"] = float(deck.get("Kantholz_erste_Lage_mm", 80))
    for col in ("Pritsche", "Fuhre_Nr", "Fuhrenoption", "Pritschenname"):
        seed[col] = deck.get(col, "")
    if ("Logische_Reihenfolge_im_Block" not in seed
            or pd.to_numeric(seed.Logische_Reihenfolge_im_Block, errors="coerce").isna().any()
            or seed.Logische_Reihenfolge_im_Block.duplicated().any()):
        return pd.DataFrame()
    return try_area_layout(seed, deck, constructing=True, **kwargs)


def try_balanced_wide_pairs(rows, deck, *, make_state, can_place, commit,
                            validate, avoid_extra_overhang=False):
    """For a tall, single wide stack, compare two ordered longitudinal stacks.

    The load stays on the same deck. All pieces keep their unloading rank;
    contiguous rank blocks form each stack. Find the mass-centred translation
    before any placement, not by shifting individual layers afterwards.
    """
    real = _real(rows).copy()
    rank = "Logische_Reihenfolge_im_Block"
    has_bundles = real.Typ.eq("Bund").any()
    if (len(real) < (2 if has_bundles else 4) or rank not in real
            or not real.Typ.isin({"Bauteil", "Bund"}).all()):
        return rows
    ranks = pd.to_numeric(real[rank], errors="coerce")
    if ranks.isna().any() or ranks.duplicated().any() or real.Einheit_ID.duplicated().any():
        return rows
    if ("Manuelle_Zone" in real and real.Manuelle_Zone.fillna("").astype(str).str.strip().ne("").any()
            or "Manuelle_Reihenfolge" in real and
            pd.to_numeric(real.Manuelle_Reihenfolge, errors="coerce").fillna(0).ne(0).any()):
        return rows
    state = make_state()
    base = state["base_wood_height"]
    width, length = state["Breite_mm"], state["Länge_mm"]
    back = state["Überhang_hinten_mm"]
    end = back + length
    usable = state["Eff_Länge_mm"]
    if (state["Runge_aktiv"] or not state["area_allow_stack"]
            or (real.Z_mm <= base+.1).sum() != 1
            or not real.Breite_mm.gt(width/2).all()
            or not real.Drehung.eq(0).all()):
        return rows
    original = _metrics(rows, deck)
    real[rank] = ranks
    units = [r for _, r in real.sort_values(rank, ascending=False).iterrows()]
    physical_ranks = {str(r.Einheit_ID): i for i, r in enumerate(units)}
    mass = sum(float(u.Gewicht_kg) for u in units)
    if mass <= 0:
        return rows
    gap = max(0., state["gap_length"])
    general = state["general_spacer_height"]
    bundle_spacer = state["layer_spacer_height"]
    def layer_gap(lower, upper):
        return 0. if lower is None else (
            bundle_spacer if lower.Typ == "Bund" or upper.Typ == "Bund" else general)
    def stack_height(stack):
        return sum(float(u.Höhe_mm)+layer_gap(stack[i-1] if i else None,u)
                   for i,u in enumerate(stack))
    from pdf_bundle_display import member_contact_faces
    def direct_contact(bottom, surface):
        return (max(0., min(bottom[1],surface[1])-max(bottom[0],surface[0]))
                * max(0., min(bottom[3],surface[3])-max(bottom[2],surface[2]))
                / max(1., (bottom[1]-bottom[0])*(bottom[3]-bottom[2])))
    ratio = max(.65, state["min_support_width_ratio"])
    # Both stack footprints have a common centre; the heavier stack may be
    # towards the front, where the permitted overhang is shorter.
    candidates = []
    for split in range(1, len(units)):
        for rear, front in ((units[:split], units[split:]), (units[split:], units[:split])):
            lr = max(float(u.Länge_mm) for u in rear)
            lf = max(float(u.Länge_mm) for u in front)
            span = lr + gap + lf
            if span > usable:
                continue
            mr = sum(float(u.Gewicht_kg) for u in rear)
            mf = mass-mr
            cx = (mr*lr/2 + mf*(lr+gap+lf/2))/mass
            start = round(max(0., min(usable-span, back+length/2-cx)), 1)
            height = base + max(stack_height(stack) for stack in (rear, front))
            delta = abs(start+cx-back-length/2)
            if height > original["height"]-50 or delta > max(original["x"]+1., length*.02):
                continue
            candidates.append((height, delta, start, rear, front, lr, lf))
    best, best_score = rows, (original["height"], original["x"], original["z"])
    for _, _, start, rear, front, lr, lf in sorted(candidates, key=lambda c: c[:3]):
        state = make_state()
        geometry = {}
        valid = True
        for stack, center in ((rear, start+lr/2), (front, start+lr+gap+lf/2)):
            z, lower, lower_face = base, None, (back,end,0.,width)
            for u in stack:
                l, w, h, m = (float(u[k]) for k in ("Länge_mm", "Breite_mm", "Höhe_mm", "Gewicht_kg"))
                x, y = round(center-l/2, 1), round((width-w)/2, 1)
                # Independently require substantial direct bearing, even when
                # generated timbers or a lower user minimum would be allowed.
                local = u.to_dict()
                local.update(X_mm=x,Y_mm=y,Z_mm=z,Drehung=0)
                bottom, top, _ = member_contact_faces(local)
                bearing = direct_contact(bottom,lower_face)
                if bearing + 1e-6 < ratio:
                    valid = False
                    break
                z += layer_gap(lower,u)
                geometry[str(u.Einheit_ID)] = (x,y,z,l,w,h,m)
                z += h
                lower, lower_face = u, top
            if not valid:
                break
        if not valid:
            continue
        # Commit across both stacks in the original physical order.
        for u in units:
            x,y,z,l,w,h,m = geometry[str(u.Einheit_ID)]
            if not can_place(state,u,x,y,z,l,w,h,m):
                valid = False
                break
            commit(state,u,x,y,z,l,w,h,0,"Zwei Längsstapel / breite Elemente gewichtsoptimiert")
        if not valid:
            continue
        proposal = pd.DataFrame(state["placements"])
        actual = _real(proposal)
        if (sorted(actual.Einheit_ID.astype(str)) != sorted(real.Einheit_ID.astype(str))
                or not _matches_placement_weights(actual, real, rounded=True)
                or not _respects_order(actual,physical_ranks)):
            continue
        for col in ("Fuhre_Nr", "Fuhrenoption", "Pritschenname"):
            if col in rows:
                proposal[col] = rows.iloc[0][col]
        quality = _metrics(proposal,deck)
        if (quality["x"] > max(original["x"]+1.,length*.02)
                or quality["y"] > original["y"]+1.
                or quality["z"] >= original["z"]
                or (avoid_extra_overhang and quality["overhang"] > original["overhang"]+1.)):
            continue
        score = (quality["height"],quality["x"],quality["z"])
        if score < best_score and validate(proposal):
            best,best_score = proposal,score
            # Candidates are ordered by height and computed centre deviation.
            break
    if best is not rows:
        trace_event("Breite_Längsstapel", Pritsche=str(deck.Pritsche),
                    vorher=original,nachher=_metrics(best,deck))
    return best
