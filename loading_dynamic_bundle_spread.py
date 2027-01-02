"""Bounded additional mixed-bundle packing, evaluated against an accepted plan.

All units remain atomic, in physical loading order. Candidate edges are taken
from real deck/surface geometry, including actual top/bottom member rectangles.
Only after replaying the original placement checks and final validators may a
candidate be used. No helper supports or rotations are invented.
"""
from __future__ import annotations
import math
import pandas as pd
from pdf_bundle_display import member_contact_faces
from loading_shelf_search import _respects_order
from loading_hybrid_compact import _union_area as union_area
from loading_diagnostics import trace_event

BUNDLE_SPREAD_REVISION = "2027-01-02.2"

def _rect_contact(a,b):
    return max(0.,min(a[1],b[1])-max(a[0],b[0]))*max(0.,min(a[3],b[3])-max(a[2],b[2]))

def _covered(rect,surfaces):
    contacts=[]
    for a in surfaces:
        t=(max(rect[0],a[0]),min(rect[1],a[1]),max(rect[2],a[2]),min(rect[3],a[3]))
        if t[1]>t[0] and t[3]>t[2]: contacts.append(t)
    return union_area(contacts)/max(1.,(rect[1]-rect[0])*(rect[3]-rect[2]))

def _translate(rect,x,y):
    return (rect[0]+x,rect[1]+x,rect[2]+y,rect[3]+y)

def _anchors(values,limit,extent):
    return list(dict.fromkeys(round(float(v),1) for v in values
                              if -.01<=v and v+extent<=limit+.01))

def pack_spread_bundles(physical_units,deck,*,init_platform_state,can_place_stable,
                        commit_place,geometry,support_chain,physical,recompute_summary,
                        base_default=80.,layer_default=40.,gap_default=100.,
                        min_support_ratio=.65,
                        max_unsupported_length_mm=0.,max_unsupported_side_mm=0.,
                        max_unsupported_length_percent=0.,max_unsupported_side_percent=0.,
                        beam_width=48,height_limit=None,span_limit=None,
                        accept_candidate=None, cog_limits=None):
    empty=pd.DataFrame()
    if physical_units.empty or len(physical_units)>26 or not physical_units["Typ"].eq("Bund").any():
        return empty,empty
    width=float(deck["Breite_mm"]);length=float(deck["Länge_mm"])
    rear=float(deck.get("Überhang_hinten_mm",0.) or 0.)
    front=float(deck.get("Überhang_vorne_mm",0.) or 0.)
    end=rear+length+front
    left_limit=0.
    if span_limit is not None:
        left_limit=max(0.,float(span_limit[0]));end=min(end,float(span_limit[1]))
    base=float(deck.get("Kantholz_erste_Lage_mm",base_default))
    spacer=float(deck.get("Einlage_zwischen_Lagen_mm",layer_default))
    general=float(deck.get("Einlage_allgemein_mm",0.) or 0.)
    top_limit=min(float(deck["Max_Höhe_mm"]),float(height_limit) if height_limit is not None else float("inf"))
    ratio=max(.65,float(min_support_ratio),float(deck.get("Mindest_Stützbreite_%",65.))/100.)
    if not all(math.isfinite(v) for v in (width,length,rear,front,base,spacer,general,ratio,top_limit)):return empty,empty
    if str(deck.get("Runge_aktiv",False)).strip().lower() in {"true","1","ja","yes","wahr","x"}:return empty,empty
    deck_rect=(rear,rear+length,0.,width)
    center_x=rear+length/2.;center_y=width/2.
    records=[]
    for _,u in physical_units.iterrows():
        L,W,H,G=(float(u[k]) for k in ("Länge_mm","Breite_mm","Höhe_mm","Gewicht_kg"))
        if not all(math.isfinite(v) for v in (L,W,H,G)) or G<=0 or min(L,W,H)<=0 or L>end+.01 or W>width+.01 or base+H>top_limit+.01:return empty,empty
        local=u.to_dict();local.update(X_mm=0.,Y_mm=0.,Z_mm=0.,Drehung=0)
        bottom,top,_=member_contact_faces(local)
        explicit=float(u.get("Einlage_unten_mm",0.) or 0.)
        insert=explicit if explicit>0 else (spacer if u["Typ"]=="Bund" else general)
        records.append((u,L,W,H,G,bottom,top,insert))
    # packed item: x,y,z,length,width,height,weight,actual-bottom,actual-top
    beam=[((),0.,0.,0.,0.,0.,0)] # rows,maxheight,sum(w*zcenter),sum(w*xcenter),sum(w*ycenter),sum(w*overhang)
    total_weight=0.
    for u,L,W,H,G,bottom,top,insert in records:
        total_weight+=G
        candidates=[];seen=set()
        for packed,max_h,mz,mx,my,mo,short_links in beam:
            planes={base:[deck_rect]}
            for r in packed:
                z=round(r[2]+r[5]+insert,1)
                if z+H<=top_limit+.01:planes.setdefault(z,[]).append(r[8])
            for z,surfaces in sorted(planes.items()):
                if z+H>top_limit+.01:continue
                xs=[rear,rear+length-L,center_x-L/2,0.,end-L]
                ys=[(width/2-W)/2,width/2+(width/2-W)/2,0.,width-W,(width-W)/2]
                if total_weight>0 and G>0:
                    xs.append((center_x*total_weight-mx)/G-L/2)
                    ys.append((center_y*total_weight-my)/G-W/2)
                for a,b,c,d in surfaces:
                    xs.extend((a-bottom[0],b-bottom[1],(a+b-bottom[0]-bottom[1])/2))
                    ys.extend((c-bottom[2],d-bottom[3],(c+d-bottom[2]-bottom[3])/2))
                for r in packed:
                    if z<r[2]+r[5]-.1 and z+H>r[2]+.1:
                        xs.extend((r[0]-L,r[0]+r[3]))
                        # Keep the configured gap between distinct ground
                        # stacks as a candidate, never requiring a fake support.
                        if z==base:xs.extend((r[0]-L-gap_default,r[0]+r[3]+gap_default))
                        ys.extend((r[1]-W,r[1]+r[4]))
                xs=[x for x in _anchors(xs,end,L) if x>=left_limit-.01];ys=_anchors(ys,width,W)
                for x in xs:
                    for y in ys:
                        if W<=width/2.+.01 and y<width/2.-.01 and y+W>width/2.+.01:continue
                        # Only horizontally non-overlapping units may share
                        # a height interval, and the lower rank must stay below.
                        bad=False
                        for r in packed:
                            if min(y+W,r[1]+r[4])-max(y,r[1])<=.1:continue
                            if min(x+L,r[0]+r[3])-max(x,r[0])<=.1:
                                # Preserve the same longitudinal ground-stack
                                # gap as the original dynamic solver.
                                if z==base and r[2]==base and max(x,r[0])-min(x+L,r[0]+r[3])<max(0.,gap_default)-.1:
                                    bad=True;break
                                continue
                            if z<r[2]+r[5]-.1 and z+H>r[2]+.1:bad=True;break
                            if z+H<=r[2]+.1:bad=True;break
                        if bad:continue
                        envelope=(x,x+L,y,y+W)
                        bf=_translate(bottom,x,y);tf=_translate(top,x,y)
                        coverage=_covered(bf,surfaces)
                        if coverage+1e-6<ratio:continue
                        # Also require sufficient envelope contact for the
                        # unchanged shared planner, which uses this geometry.
                        if _covered(envelope,surfaces)+1e-6<ratio:continue
                        row=(x,y,z,L,W,H,G,bf,tf)
                        next_rows=packed+(row,)
                        signature=tuple((r[0],r[1],r[2]) for r in next_rows)
                        if signature in seen:continue
                        seen.add(signature)
                        nh=max(max_h,z+H);nz=mz+G*(z+H/2)
                        nx=mx+G*(x+L/2);ny=my+G*(y+W/2)
                        no=mo+G*(max(0.,rear-x)+max(0.,x+L-rear-length))
                        # Height is the primary goal. Use mass-aware centering
                        # and lower center of mass to resolve competing positions.
                        dx=abs(nx/total_weight-center_x);dy=abs(ny/total_weight-center_y)
                        short_on_short=short_links+int(L<=length*.28 and any(
                            r[3]<=length*.28 and abs(r[2]+r[5]+insert-z)<.2
                            and _rect_contact(bf,r[8])>1. for r in packed))
                        score=(nh, nz/total_weight + .15*dx+.3*dy+.1*no/total_weight + 75.*short_on_short,
                               dx+dy,no/total_weight,-coverage)
                        candidates.append((score,(next_rows,nh,nz,nx,ny,no,short_on_short)))
        if not candidates:
            trace_event("Bundflächen: Suchfront ohne gültige Position", pritsche=str(deck.get("Pritsche","")), einheiten=len(records), verarbeitet=len(beam[0][0]) if beam else 0)
            return empty,empty
        candidates.sort(key=lambda c:c[0])
        beam=[]; shapes=set()
        for _,c in candidates:
            shape=tuple((round(r[0]/500.),int((r[1]+r[4]/2)>=width/2),round(r[2]/50.)) for r in c[0])
            if shape in shapes:continue
            shapes.add(shape);beam.append(c)
            if len(beam)>=beam_width:break
    deck_df=pd.DataFrame([deck])
    ranks={str(u["Einheit_ID"]):i for i,(u,*_) in enumerate(records)}

    def center_lanes(packed):
        # Translate a whole independent lane, not each tier independently:
        # all internal overlap geometry and the physical unload order remain.
        # The shift must retain the required deck contact at every base unit.
        if any(r[4]>width/2.+.01 or
               (r[1]<width/2.-.01 and r[1]+r[4]>width/2.+.01) for r in packed):
            return packed
        out=list(packed)
        for lane in (0,1):
            ids=[i for i,r in enumerate(out) if int(r[1]+r[4]/2>=width/2)==lane]
            weight=sum(out[i][6] for i in ids)
            if not ids or weight<=0.:continue
            lo=max(left_limit-out[i][0] for i in ids)
            hi=min(end-out[i][0]-out[i][3] for i in ids)
            for i in ids:
                r=out[i]
                if r[2]>base+.1:continue
                for x0,x1 in ((r[0],r[0]+r[3]),r[7][:2]):
                    contact=ratio*(x1-x0)
                    lo=max(lo,rear+contact-x1)
                    hi=min(hi,rear+length-contact-x0)
            if hi<lo:continue
            total=sum(r[6]*(r[0]+r[3]/2) for r in out)
            dx=round(max(lo,min(hi,(center_x*total_weight-total)/weight)),1)
            if abs(dx)<.1:continue
            for i in ids:
                x,y,z,L,W,H,G,bf,tf=out[i]
                out[i]=(round(x+dx,1),y,z,L,W,H,G,_translate(bf,dx,0.),_translate(tf,dx,0.))
        return tuple(out)

    beam.sort(key=lambda c:(c[1],c[6],abs(c[3]/total_weight-center_x)+2*abs(c[4]/total_weight-center_y),
                            c[2]/total_weight,c[5]/total_weight))
    finalists=[]
    for packed,*rest in beam:
        for variant in (center_lanes(packed),packed):
            dx=abs(sum(r[6]*(r[0]+r[3]/2) for r in variant)/total_weight-center_x)
            dy=abs(sum(r[6]*(r[1]+r[4]/2) for r in variant)/total_weight-center_y)
            finalists.append(((rest[0],rest[5],dx+2*dy,rest[1]),variant))
    finalists.sort(key=lambda c:c[0])
    checked=set()
    for _,packed in finalists:
        signature=tuple((round(r[0],1),r[1],r[2]) for r in packed)
        if signature in checked:continue
        checked.add(signature)
        if cog_limits is not None:
            dx=abs(sum(r[6]*(r[0]+r[3]/2) for r in packed)/total_weight-center_x)
            dy=abs(sum(r[6]*(r[1]+r[4]/2) for r in packed)/total_weight-center_y)
            # Bound selected finalists against the original plan; use a
            # small allowance for rounded placement weights. The final
            # authoritative check below still enforces the exact bounds.
            if dx>cog_limits[0]+.1 or dy>cog_limits[1]+.1:
                continue
        actual_ok=True
        for j,r in enumerate(packed):
            if (r[0]<left_limit-.01 or r[0]+r[3]>end+.01
                    or r[1]<-.01 or r[1]+r[4]>width+.01 or r[2]+r[5]>top_limit+.01):
                actual_ok=False;break
            supporting=[deck_rect] if r[2]<=base+.1 else [
                lower[8] for i,lower in enumerate(packed)
                if i!=j and abs(lower[2]+lower[5]+records[j][7]-r[2])<=.2
            ]
            if (_covered(r[7],supporting)+1e-6<ratio
                    or _covered((r[0],r[0]+r[3],r[1],r[1]+r[4]),supporting)+1e-6<ratio):
                actual_ok=False;break
        if not actual_ok:continue
        state=init_platform_state(deck,base_default,layer_default,gap_default)
        state.update(consider_generated_supports=False,prevent_wide_on_narrow=True,
                     min_support_width_ratio=ratio,prefer_support_quality=True,
                     max_unsupported_length_mm=max_unsupported_length_mm,
                     max_unsupported_side_mm=max_unsupported_side_mm,
                     max_unsupported_length_percent=max_unsupported_length_percent,
                     max_unsupported_side_percent=max_unsupported_side_percent)
        for (u,*_),r in zip(records,packed):
            x,y,z,L,W,H,G,_,_=r
            local=dict(state)
            local["placements"]=[p for p in state["placements"] if
                min(x+L,p["X_mm"]+p["Länge_mm"])-max(x,p["X_mm"])>.1 and
                min(y+W,p["Y_mm"]+p["Breite_mm"])-max(y,p["Y_mm"])>.1]
            if not can_place_stable(local,u,x,y,z,L,W,H,G):break
            commit_place(state,u,x,y,z,L,W,H,0,"Dynamische Längsverladung / Bundflächen verteilt")
        else:
            candidate=pd.DataFrame(state["placements"])
            if (len(candidate)==len(records) and _respects_order(candidate,ranks)
                    and geometry(candidate,deck_df).empty and support_chain(candidate,deck_df).empty
                    and physical(candidate).empty):
                if accept_candidate is None or accept_candidate(candidate):
                    return candidate,recompute_summary(candidate,deck_df)
    trace_event("Bundflächen: keine übernehmbare Endanordnung",
                pritsche=str(deck.get("Pritsche","")), einheiten=len(records),
                endkandidaten=len(checked))
    return empty,empty
