"""Interactive 3D loading plan with physical rear/front and overhang coordinates.

Only presentation. No planner algorithm or physical timber rendering is changed.
For x:
  internal X = rear allowance + x_from_rear_deck_edge
  rear physical deck edge  = 0 mm
  front physical deck edge = deck length
  rear overhang is negative X; front overhang exceeds deck length.
This matches the existing loading PDF convention.
"""
from __future__ import annotations

import math
import pandas as pd
import plotly.graph_objects as go


LOAD_HELPERS = frozenset(("Kantholz", "Unterbau", "Lagenholz", "Bundeinlage", "Einlage"))


def overhang_dimensions(placements, platform):
    """Real overhang and allowed clearance, measured from the deck ends."""
    deck = float(platform.get("Länge_mm", 0.) or 0.)
    back_allowed = float(platform.get("Überhang_hinten_mm", 0.) or 0.)
    front_allowed = float(platform.get("Überhang_vorne_mm", 0.) or 0.)
    if placements is None or placements.empty:
        lo, hi = 0., deck
    else:
        real = placements[
            ~placements.get("Typ", pd.Series(dtype=str)).astype(str).isin(LOAD_HELPERS)
        ].copy()
        if real.empty:
            lo, hi = 0., deck
        else:
            x = pd.to_numeric(real["X_mm"], errors="coerce")
            length = pd.to_numeric(real["Länge_mm"], errors="coerce")
            lo = float(x.min()) - back_allowed
            hi = float((x + length).max()) - back_allowed
    return {
        "deck_length_mm": deck,
        "deck_rear_internal_x_mm": back_allowed,
        "deck_front_internal_x_mm": back_allowed + deck,
        "rear_overhang_mm": round(max(0., -lo), 1),
        "front_overhang_mm": round(max(0., hi-deck), 1),
        "rear_allowed_mm": back_allowed,
        "front_allowed_mm": front_allowed,
        "load_start_from_rear_mm": round(lo, 1),
        "load_end_from_rear_mm": round(hi, 1),
    }


def _cuboid(x0, x1, y0, y1, z0, z1, color, opacity, hover, name):
    xs = [x0, x1, x1, x0, x0, x1, x1, x0]
    ys = [y0, y0, y1, y1, y0, y0, y1, y1]
    zs = [z0, z0, z0, z0, z1, z1, z1, z1]
    # 12 triangles, two per face
    i = [0,0,4,4,0,0,1,1,2,2,3,3]
    j = [1,2,6,7,1,5,2,6,3,7,0,4]
    k = [2,3,5,6,5,4,6,5,7,6,4,7]
    mesh = go.Mesh3d(
        x=xs, y=ys, z=zs, i=i, j=j, k=k,
        color=color, opacity=opacity, flatshading=True,
        name=name, hovertemplate=hover+"<extra></extra>", showlegend=False,
    )
    segments = (
        (0,1),(1,2),(2,3),(3,0), (4,5),(5,6),(6,7),(7,4),
        (0,4),(1,5),(2,6),(3,7),
    )
    ex, ey, ez = [], [], []
    for a, b in segments:
        ex.extend([xs[a], xs[b], None])
        ey.extend([ys[a], ys[b], None])
        ez.extend([zs[a], zs[b], None])
    outline = go.Scatter3d(
        x=ex,y=ey,z=ez,mode="lines",
        line=dict(color="#344054",width=2),hoverinfo="skip",showlegend=False,
    )
    return mesh, outline


def make_loading_3d_figure(placements, platform):
    """Return a rotatable Plotly diagram with deck edges and actual overhang."""
    name = str(platform.get("Pritsche", "Pritsche"))
    width = float(platform.get("Breite_mm", 0.) or 0.)
    metrics = overhang_dimensions(placements, platform)
    length = metrics["deck_length_mm"]
    shift = metrics["deck_rear_internal_x_mm"]
    if length <= 0 or width <= 0:
        raise ValueError("Pritschenlänge und -breite müssen positiv sein")
    loaded = placements.loc[
        placements["Pritsche"].astype(str).eq(name)
        & ~placements["Typ"].astype(str).isin(LOAD_HELPERS)
        & placements["X_mm"].notna()
    ].copy() if placements is not None and not placements.empty else pd.DataFrame()

    # The deck itself remains a neutral transparent slab, not a fictional
    # 80 mm Kantholz. Actual support timber drawings stay in the existing PDF.
    fig = go.Figure()
    for tr in _cuboid(0., length, 0., width, -50., 0.,
                      "#9ca3af", .18,
                      "Physische Pritsche<br>Hinten X=0 mm<br>"
                      f"Vorne X={length:.0f} mm", "Pritschenfläche"):
        fig.add_trace(tr)

    height_max = 200.
    colors = ("#d3974c","#5f86ac","#9272ac","#4b9a88")
    for _, row in loaded.iterrows():
        x0 = float(row["X_mm"])-shift
        x1 = x0+float(row["Länge_mm"])
        y0 = float(row["Y_mm"])
        y1 = y0+float(row["Breite_mm"])
        z0 = float(row["Z_mm"])
        z1 = z0+float(row["Höhe_mm"])
        height_max = max(height_max, z1)
        part_name = str(row.get("Ansicht_Label", row.get("Bauteile", row.get("Einheit_ID",""))))
        length_mm = x1-x0
        cat = 0 if length_mm <= 1800 else 1 if length_mm <= 4000 else 2 if length_mm <= 9000 else 3
        hover = (
            f"<b>{part_name}</b><br>"
            f"X von hinten: {x0:.0f} bis {x1:.0f} mm<br>"
            f"Y: {y0:.0f} bis {y1:.0f} mm<br>"
            f"Z: {z0:.0f} bis {z1:.0f} mm<br>"
            f"L × B × H: {length_mm:.0f} × {y1-y0:.0f} × {z1-z0:.0f} mm"
        )
        for tr in _cuboid(x0,x1,y0,y1,z0,z1,colors[cat],.77,hover,part_name):
            fig.add_trace(tr)

    extent = max(350., height_max*.18)
    rear_allow = metrics["rear_allowed_mm"]
    front_allow = metrics["front_allowed_mm"]
    x_left = min(-rear_allow, metrics["load_start_from_rear_mm"], 0.)
    x_right = max(length+front_allow, metrics["load_end_from_rear_mm"], length)
    # True physical ends are fixed red vertical lines; allowed / used
    # projection is visibly outside the gray deck without changing its size.
    for x, label in ((0., "HINTEN · X=0"), (length, f"VORNE · X={length:.0f}")):
        fig.add_trace(go.Scatter3d(
            x=[x,x], y=[0,width], z=[0,0], mode="lines",
            line=dict(color="#d32f2f",width=7),
            hovertemplate=label+"<extra></extra>",showlegend=False,
        ))
        fig.add_trace(go.Scatter3d(
            x=[x],y=[width*.5],z=[-extent*.55],
            mode="text",text=[label],
            textfont=dict(size=11,color="#d32f2f"),
            hoverinfo="skip",showlegend=False,
        ))
    # Signed X axis: towards the front is positive, rear overhang negative.
    for x0,x1,label,color in (
        (-rear_allow,0.,f"hinten erlaubt: {rear_allow:.0f} mm","#64748b"),
        (length,length+front_allow,
         f"vorne erlaubt: {front_allow:.0f} mm","#64748b"),
    ):
        if abs(x1-x0)>.1:
            fig.add_trace(go.Scatter3d(
                x=[x0,x1],y=[width*.55,width*.55],z=[-extent*.25]*2,
                mode="lines",line=dict(color=color,width=4,dash="dash"),
                hovertemplate=label+"<extra></extra>",showlegend=False,
            ))
    # Extent markers: measured from actual load, not just configured limit.
    for x0,x1,label in (
        (metrics["load_start_from_rear_mm"], 0.,
         f"Überhang hinten tatsächlich: {metrics['rear_overhang_mm']:.0f} mm"),
        (length,metrics["load_end_from_rear_mm"],
         f"Überhang vorne tatsächlich: {metrics['front_overhang_mm']:.0f} mm"),
    ):
        if abs(x1-x0)>.1:
            fig.add_trace(go.Scatter3d(
                x=[x0,x1],y=[-width*.08,-width*.08],z=[-extent*.15]*2,
                mode="lines+markers",marker=dict(size=4,color="#d97706"),
                line=dict(color="#d97706",width=9),
                hovertemplate=label+"<extra></extra>",showlegend=False,
            ))
    fig.update_layout(
        title=(f"{name} · 3D mit Heck-/Frontkoordinaten · "
               f"Überhang hinten {metrics['rear_overhang_mm']:.0f} mm / "
               f"vorne {metrics['front_overhang_mm']:.0f} mm"),
        height=720,
        margin=dict(l=0,r=0,b=0,t=50),
        scene=dict(
            xaxis=dict(title="X von hinten nach vorne (mm)",
                       range=[x_left-180,x_right+180]),
            yaxis=dict(title="Y Breite (mm)",range=[-width*.12,width*1.12]),
            zaxis=dict(title="Z Höhe (mm)",range=[-extent,height_max+extent*.35]),
            aspectmode="data",
            camera=dict(eye=dict(x=1.35,y=-1.7,z=.9)),
        ),
        showlegend=False,
    )
    return fig
