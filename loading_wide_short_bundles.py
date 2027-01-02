"""Conservative postpass for exposed mixed bundles with stacked short members.

Keep every other unit and the entire deck assignment unchanged. Split only a
contiguous upper run of short members, and use actual exposed support faces.
No independent short pieces are transported as one strapped, multi-column bundle.
"""
from __future__ import annotations
import math
import time
import pandas as pd

from loading_hybrid_compact import _union_area
from loading_shelf_search import _respects_order, HELPERS
from pdf_bundle_display import member_contact_faces
from loading_diagnostics import trace_event

SHORT_BUNDLE_REVISION = "2027-01-02.7"


def _overlap(a, b):
    return min(a[1], b[1])-max(a[0], b[0]) > .1 and min(a[3], b[3])-max(a[2], b[2]) > .1


def _rect(row):
    return (float(row.X_mm), float(row.X_mm+row.Länge_mm),
            float(row.Y_mm), float(row.Y_mm+row.Breite_mm))


def _coverage(rect, surfaces):
    contacts = [(max(rect[0],r[0]), min(rect[1],r[1]),
                 max(rect[2],r[2]), min(rect[3],r[3])) for r in surfaces]
    contacts = [r for r in contacts if r[1]>r[0] and r[3]>r[2]]
    return _union_area(contacts) / max(1., (rect[1]-rect[0])*(rect[3]-rect[2]))


def _short_run(unit):
    if str(unit.Typ) != "Bund":
        return 0
    try:
        lengths = [float(v) for v in str(unit.Einzellängen_mm).split("|")]
        if len(lengths)!=int(unit.Anzahl_Bauteile) or not all(math.isfinite(x) and x>0 for x in lengths):
            return 0
    except (TypeError,ValueError,OverflowError):
        return 0
    limit = .55 * max(lengths)
    n = 0
    for value in lengths:
        if value > limit:
            break
        n += 1
    # Two or more short stacked upper members; retain a real long bundle.
    return n if n >= 2 and len(lengths)-n >= 2 else 0


def spread_short_bundle_tops(placements, units, decks, source_parts, *,
                             build_units, make_state, can_place, commit, validate,
                             metrics):
    """Return unchanged plan unless complete checked improvement is found.

    Only unrestricted, automatic wide/bundle mode calls this routine. Original
    part sequence is matched exactly, never inferred from a label sort.
    """
    if placements.empty or units.empty or decks.empty:
        return placements, units, []
    if not {"Pritschenblock","Logische_Reihenfolge_im_Block","Bauteile_Liste"} <= set(units):
        return placements, units, []
    if units.Einheit_ID.duplicated().any():
        return placements, units, []
    ordered = pd.concat([units.loc[units.Pritschenblock.eq(d.Pritsche)].sort_values(
        "Logische_Reihenfolge_im_Block") for _,d in decks.iterrows()], ignore_index=True)
    labels = [str(r.get("Bauteilnummer") or r.get("Name")) for _,r in source_parts.iterrows()]
    expected = [part for group in ordered.Bauteile_Liste for part in str(group).split("|")]
    if expected != labels or len(ordered)!=len(units):
        return placements, units, []
    segments = {}
    cursor = 0
    for _, u in ordered.iterrows():
        n = int(u.Anzahl_Bauteile)
        segments[str(u.Einheit_ID)] = source_parts.iloc[cursor:cursor+n].reset_index(drop=True)
        cursor += n
    current, current_units = placements.copy(), units.copy()
    ids = set(current_units.Einheit_ID.astype(str))
    next_id = max((int(i[1:]) for i in ids if len(i)>1 and i[1:].isdigit()), default=0)+1
    report = []
    for _, deck in decks.iterrows():
        pname = str(deck.Pritsche)
        # Each pass addresses an exposed upper run in exactly one bundle;
        # independent old towers need no geometrical movement.
        targets = current_units.loc[current_units.Pritschenblock.eq(pname)].copy()
        deadline = time.monotonic()+8.
        for _, original_unit in targets.iterrows():
            if time.monotonic() >= deadline:
                break
            n = _short_run(original_unit)
            if not n or n > 6 or len(targets) > 26:
                continue
            uid = str(original_unit.Einheit_ID)
            group = current.loc[current.Pritsche.eq(pname)].copy()
            if group.Typ.isin(HELPERS).any():
                continue
            old = group.loc[group.Einheit_ID.eq(uid)]
            if len(old)!=1 or float(old.iloc[0].Drehung)!=0:
                continue
            old = old.iloc[0]
            # Do not dismantle a load-bearing bundle or disrupt helpers.
            above = group.loc[group.Z_mm >= float(old.Z_mm+old.Höhe_mm)-.1]
            if any(_overlap(_rect(old),_rect(r)) for _,r in above.iterrows()):
                continue
            source = segments[uid]
            base = build_units(source.iloc[n:], True)
            singles = build_units(source.iloc[:n], False)
            if len(base)!=1 or str(base.iloc[0].Typ)!="Bund" or len(singles)!=n:
                continue
            if any(abs(float(base.iloc[0][k])-float(old[k]))>.1 for k in ("Länge_mm","Breite_mm")):
                continue
            base=base.copy(); singles=singles.copy()
            base["Einheit_ID"]=uid
            singles["Einheit_ID"]=[f"E{next_id+i:04d}" for i in range(n)]
            if set(singles.Einheit_ID)&ids:
                continue
            new_block=pd.concat([singles,base],ignore_index=True)
            new_block["Pritschenblock"]=pname
            new_block["Bundbildung"]="Kurze obere Elemente einzeln verteilt / ursprüngliche Reihenfolge"
            deck_units=current_units.loc[current_units.Pritschenblock.eq(pname)].sort_values("Logische_Reihenfolge_im_Block")
            idx=deck_units.Einheit_ID.tolist().index(uid)
            trial_units=pd.concat([deck_units.iloc[:idx],new_block,deck_units.iloc[idx+1:]],ignore_index=True)
            trial_units["Logische_Reihenfolge_im_Block"]=range(1,len(trial_units)+1)
            unit_map=trial_units.set_index("Einheit_ID",drop=False)
            fixed=group.loc[~group.Einheit_ID.eq(uid)].copy()
            fixed["Logische_Reihenfolge_im_Block"]=fixed.Einheit_ID.map(unit_map.Logische_Reihenfolge_im_Block)
            # The retained bundle has identical footprint/position. Old
            # support geometry below it is unchanged, only mass/height differ.
            new_base=old.to_dict()
            for col,val in unit_map.loc[uid].items():
                if col in new_base:
                    new_base[col]=val
            new_base["Gewicht_kg"]=round(float(new_base["Gewicht_kg"]),2)
            fixed=pd.concat([fixed,pd.DataFrame([new_base])],ignore_index=True)
            max_h=float((group.Z_mm+group.Höhe_mm).max())
            before=metrics(group,deck)
            ranks={str(r.Einheit_ID): -int(r.Logische_Reihenfolge_im_Block) for _,r in trial_units.iterrows()}
            beam=[(fixed,(),0)]
            deck_length=float(deck.Länge_mm); deck_width=float(deck.Breite_mm)
            center_x=float(deck.Überhang_hinten_mm)+deck_length/2
            center_y=deck_width/2
            spacing=float(deck.get("Einlage_zwischen_Lagen_mm",40.))
            general=float(deck.get("Einlage_allgemein_mm",0.))
            moving=list(singles.Einheit_ID)[::-1]
            for short_id in moving:
                if time.monotonic() >= deadline:
                    beam=[]
                    break
                unit=unit_map.loc[short_id]
                l,w,h,m=(float(unit[k]) for k in ("Länge_mm","Breite_mm","Höhe_mm","Gewicht_kg"))
                rank=int(unit.Logische_Reihenfolge_im_Block)
                candidates=[]
                for existing,zs,links in beam:
                    if time.monotonic() >= deadline:
                        break
                    surfaces={}
                    for _,r in existing.iterrows():
                        if int(r.Logische_Reihenfolge_im_Block)<=rank:
                            continue
                        gap=spacing if str(r.Typ)=="Bund" else general
                        z=round(float(r.Z_mm+r.Höhe_mm)+gap,1)
                        if z+h>max_h+.1:
                            continue
                        surfaces.setdefault(z,[]).append((member_contact_faces(r)[1],str(r.Einheit_ID)))
                    state=make_state(deck,existing)
                    for z,faces in surfaces.items():
                        rects=[a for a,_ in faces]
                        xs={center_x-l/2};ys={center_y-w/2}
                        for a,b,c,d in rects:
                            xs.update((a,b-l,(a+b-l)/2))
                            ys.update((c,d-w,(c+d-w)/2))
                        for _,r in existing.iterrows():
                            if float(r.Z_mm)<z+h-.1 and float(r.Z_mm+r.Höhe_mm)>z+.1:
                                xs.update((r.X_mm-l,r.X_mm+r.Länge_mm))
                                ys.update((r.Y_mm-w,r.Y_mm+r.Breite_mm))
                        for x in sorted({round(v,1) for v in xs}):
                            if time.monotonic() >= deadline:
                                break
                            for y in sorted({round(v,1) for v in ys}):
                                box=(x,x+l,y,y+w)
                                # New small pieces may only use actual,
                                # fully covered bearing surfaces. No free-end
                                # placement or unverified packing timber.
                                if _coverage(box,rects)<.99999:
                                    continue
                                if any(_overlap(box,_rect(r)) and
                                       (float(r.Z_mm)<z+h-.1 and float(r.Z_mm+r.Höhe_mm)>z+.1
                                        or float(r.Z_mm+r.Höhe_mm)<=z+.1 and int(r.Logische_Reihenfolge_im_Block)<rank
                                        or float(r.Z_mm)>=z+h-.1 and int(r.Logische_Reihenfolge_im_Block)>rank)
                                       for _,r in existing.iterrows()):
                                    continue
                                if not can_place(state,unit,x,y,z,l,w,h,m):
                                    continue
                                # Regenerate only the new row; require no
                                # additional timber in the candidate state.
                                temp=dict(state);temp["placements"]=list(state["placements"])
                                old_count=len(temp["placements"])
                                placed=commit(temp,unit,x,y,z,l,w,h,0,"Kurzteile auf freier Bundfläche verteilt")
                                if len(temp["placements"])!=old_count+1:
                                    continue
                                new=pd.concat([existing,pd.DataFrame([placed])],ignore_index=True)
                                link=links+int(any(i in moving and _overlap(box,r) for r,i in faces))
                                q=metrics(new,deck)
                                new_zs=zs+(z,)
                                key=(link,max(new_zs),sum(new_zs),q["x"]+3*q["y"],
                                     abs(x+l/2-center_x),x,y)
                                candidates.append((key,(new,new_zs,link)))
                if not candidates:
                    beam=[]
                    break
                candidates.sort(key=lambda c:c[0])
                beam=[];seen=set()
                for _,entry in candidates:
                    geometry=tuple(zip(entry[0].X_mm.tail(len(entry[1])),entry[0].Y_mm.tail(len(entry[1])),entry[1]))
                    if geometry in seen:
                        continue
                    seen.add(geometry);beam.append(entry)
                    if len(beam)>=24:
                        break
            for candidate,zs,links in beam:
                if links>=n-1:
                    # A full short-on-short tower is not an improvement,
                    # even if its coordinates or unit IDs have changed.
                    continue
                q=metrics(candidate,deck)
                if (q["height"]>max_h+.1
                        or q["x"]>max(before["x"]+50.,deck_length*.04)
                        or q["y"]>max(before["y"]+25.,deck_width*.02)
                        or not _respects_order(candidate,ranks)
                        or not validate(candidate,group,deck)):
                    continue
                current=pd.concat([current.loc[~current.Pritsche.eq(pname)],candidate],ignore_index=True)
                current_units=pd.concat([current_units.loc[~current_units.Pritschenblock.eq(pname)],trial_units],ignore_index=True)
                ids.update(singles.Einheit_ID);next_id+=n
                info=dict(Pritsche=pname,Bund=uid,Kurzteile=n,alte_Ladehöhe=max_h,
                          neue_Ladehöhe=q["height"],Kurzteil_Lagen=len(set(zs)),
                          Kurzteile_auf_Kurzteilen=links)
                report.append(info);trace_event("Bund-Kurzteile verteilt",**info)
                break
    if report:
        current_units = pd.concat([current_units.loc[current_units.Pritschenblock.eq(d.Pritsche)]
                                   .sort_values("Logische_Reihenfolge_im_Block")
                                   for _,d in decks.iterrows()],ignore_index=True)
    return current,current_units,report
