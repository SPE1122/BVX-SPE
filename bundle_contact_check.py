"""Additional targeted check for the actual bottom of a centered, upright bundle.

Existing envelope-based planning, collision and unloading checks remain intact.
This module checks actual external contact of the newly centered bottom and
reports a separate advisory when the internal contact is below the configured
plan threshold. The latter is not a lifting or strap assessment.
"""
from __future__ import annotations
import math
import pandas as pd
from pdf_bundle_display import member_contact_faces, expand_bundle_display_rows

COLS = ["Typ", "Pritsche", "Einheit_ID", "Warnung", "Details"]


def _number(value, default=0.):
    try:
        v=float(value)
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _intersect(a,b):
    box=(max(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),min(a[3],b[3]))
    return box if box[1]>box[0] and box[3]>box[2] else None


def _area(box):
    return max(0.,box[1]-box[0])*max(0.,box[3]-box[2]) if box is not None else 0.


def centered_bundle_contact_issues(placements, platforms, rect_union_area, *, include_internal=False):
    issues=[]
    if placements is None or placements.empty or platforms is None or platforms.empty:
        return pd.DataFrame(columns=COLS)
    for _, deck in platforms.iterrows():
        name=str(deck.get("Pritsche",""))
        group=placements.loc[placements["Pritsche"].astype(str).eq(name)
                             & placements["X_mm"].notna()]
        if group.empty or not group["Typ"].astype(str).eq("Bund").any():
            continue
        ratio=max(0.,min(1.,_number(deck.get("Mindest_Stützbreite_%"),65.)/100.))
        base=_number(deck.get("Kantholz_erste_Lage_mm"))
        deck_x=_number(deck.get("Überhang_hinten_mm"))
        deck_rect=(deck_x,deck_x+_number(deck.get("Länge_mm")),0.,_number(deck.get("Breite_mm")))
        # The real upper face of each unrotated bundle, not its fictitious envelope.
        records=[]
        for idx,row in group.iterrows():
            if _number(row.get("Länge_mm"))<=0 or _number(row.get("Breite_mm"))<=0:
                continue
            try:
                bottom,top,centered=member_contact_faces(row)
            except (ValueError,TypeError,KeyError,OverflowError):
                continue
            records.append((idx,row,bottom,top,centered))
        for idx,row,bottom,_top,centered in records:
            z=_number(row.get("Z_mm"))
            affected=bool(centered)
            if z<=base+1.:
                if not affected:
                    continue
                contacts=[_intersect(bottom,deck_rect)]
            else:
                contacts=[]
                spacer=_number(row.get("Einlage_unten_mm"))
                if spacer<=0:
                    spacer=_number(deck.get("Einlage_zwischen_Lagen_mm"))
                for lower_idx,lower,_lb,lower_top,_lc in records:
                    if lower_idx==idx:
                        continue
                    gap=z-(_number(lower.get("Z_mm"))+_number(lower.get("Höhe_mm")))
                    if -1.<=gap<3. or (spacer>0 and abs(gap-spacer)<=1.):
                        contacts.append(_intersect(bottom,lower_top))
                        if _lc:
                            lx,ly=_number(lower.get("X_mm")),_number(lower.get("Y_mm"))
                            lower_envelope=(lx,lx+_number(lower.get("Länge_mm")),
                                            ly,ly+_number(lower.get("Breite_mm")))
                            if _intersect(bottom,lower_envelope):
                                affected=True
            if not affected:
                continue
            real_area=rect_union_area([c for c in contacts if c is not None])
            external=real_area/max(1.,_area(bottom))
            uid=str(row.get("Einheit_ID",""))
            if external+1e-6<ratio or real_area<=0.:
                issues.append(dict(Typ="Auflagekette",Pritsche=name,Einheit_ID=uid,
                    Warnung="Tatsächliche Auflage am mittig gebildeten Bund unzureichend",
                    Details=f"Tatsächliche Auflage {external*100:.1f}% / Mindestauflage {ratio*100:.0f}%"))
            if include_internal and centered:
                members=expand_bundle_display_rows(pd.DataFrame([row]), center_bottom=True)
                def member_rect(member):
                    x,y=float(member["X_mm"]),float(member["Y_mm"])
                    return x,x+float(member["Länge_mm"]),y,y+float(member["Breite_mm"])
                for i in range(1,len(members)):
                    lower_rect=member_rect(members.iloc[i-1])
                    upper_rect=member_rect(members.iloc[i])
                    internal=_area(_intersect(lower_rect,upper_rect))/max(1.,_area(upper_rect))
                    if internal+1e-6<ratio:
                        issues.append(dict(Typ="Bundauflage intern",Pritsche=name,Einheit_ID=uid,
                            Warnung="Kontaktfläche im Bund unter Planungsrichtwert – Auflage/Gurte prüfen",
                            Details=f"Lage {i} → {i+1} (unten nach oben): Kontakt {internal*100:.1f}% / Richtwert {ratio*100:.0f}%; keine Hebe- oder Gurtfreigabe"))
    return pd.DataFrame(issues,columns=COLS)
