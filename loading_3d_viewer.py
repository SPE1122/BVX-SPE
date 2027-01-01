"""Interactive 3D loading plan with physical rear/front and overhang coordinates.

Only presentation. Bundle members follow the existing PDF geometry convention;
no planner algorithm, placement, weight or support calculation is changed.
For x:
  internal X = rear allowance + x_from_rear_deck_edge
  rear physical deck edge  = 0 mm
  front physical deck edge = deck length
  rear overhang is negative X; front overhang exceeds deck length.
This matches the existing loading PDF convention.
"""
from __future__ import annotations

from html import escape
import pandas as pd
import plotly.graph_objects as go

from pdf_bundle_display import expand_bundle_display_rows, compact_bundle_label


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


def _cuboid(x0, x1, y0, y1, z0, z1, color, opacity, hover, name, *,
            legendgroup=None, legend_label=None, showlegend=False):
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
        name=legend_label or name, hovertemplate=hover+"<extra></extra>",
        legendgroup=legendgroup, showlegend=showlegend,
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
        line=dict(color="#344054",width=3),hoverinfo="skip",showlegend=False,
        legendgroup=legendgroup,
    )
    return mesh, outline


def _part_rows_for_view(row):
    """Use the PDF's display-only bundle expansion and actual part numbers.

    The original bundle row remains the planning/weight/support source.
    The bottom member shares the same centering convention as the PDF.
    Invalid metadata stays an envelope.
    """
    if str(row.get("Typ", "")) != "Bund":
        return [row], False
    source = row.copy()
    # Keep selected display attributes for the visible labels and actual IDs
    # separately for the hover details.
    actual_ids = str(source.get("Bauteile_Liste", "")).split("|")
    try:
        count = int(source.get("Anzahl_Bauteile", 0))
    except (TypeError, ValueError, OverflowError):
        return [row], False
    if len(actual_ids) != count or not all(v.strip() for v in actual_ids):
        # Do not invent IDs or coordinates when member data is incomplete.
        return [row], False
    expanded = expand_bundle_display_rows(pd.DataFrame([source]), center_bottom=True)
    if len(expanded) != count or not expanded["Typ"].astype(str).eq("Bauteil").all():
        return [row], False
    return [member for _, member in expanded.iterrows()], True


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
    bundle_colors = ("#d3974c", "#5f86ac", "#9272ac", "#4b9a88",
                     "#c77c70", "#b3a153", "#6d97a8", "#a18a75")
    bundle_index = 0
    shown_groups = set()
    for _, unit in loaded.iterrows():
        is_bundle = str(unit.get("Typ", "")) == "Bund"
        unit_id = str(unit.get("Einheit_ID", ""))
        if is_bundle:
            group = f"bundle:{unit_id}"
            group_label = f"Bund {unit_id}"
            color = bundle_colors[bundle_index % len(bundle_colors)]
            bundle_index += 1
        else:
            group = "single-parts"
            group_label = "Einzelbauteile"
            color = "#a3aeb8"

        members, expanded = _part_rows_for_view(unit)
        for i, row in enumerate(members):
            x0 = float(row["X_mm"])-shift
            x1 = x0+float(row["Länge_mm"])
            y0 = float(row["Y_mm"])
            y1 = y0+float(row["Breite_mm"])
            z0 = float(row["Z_mm"])
            z1 = z0+float(row["Höhe_mm"])
            height_max = max(height_max, z1)
            part_name = str(row.get("Bauteile_Liste", "") or
                            row.get("Ansicht_Label", row.get("Bauteile", unit_id)))
            chosen_label = str(row.get("Ansicht_Label", "") or part_name).strip()
            if chosen_label.lower() in ("", "nan", "none"):
                chosen_label = part_name
            visible_label = (f"{compact_bundle_label(unit_id)}:{chosen_label}"
                             if expanded else chosen_label if not is_bundle
                             else compact_bundle_label(unit_id))
            title = f"<b>{escape(part_name)}</b><br>"
            if chosen_label != part_name:
                title += f"Beschriftung: {escape(chosen_label)}<br>"
            if expanded:
                index_from_top = len(members)-i
                title += (f"{escape(group_label)} · Element {index_from_top}/{len(members)} "
                          "in Bundliste<br>")
                if i==0:
                    dx=float(row["X_mm"])-float(unit["X_mm"])
                    dy=float(row["Y_mm"])-float(unit["Y_mm"])
                    if dx>.01 or dy>.01:
                        title += f"Unterstes Element mittig · Versatz X {dx:g} / Y {dy:g} mm<br>"
            elif is_bundle:
                title = (f"<b>{escape(group_label)}</b><br>"
                         f"{escape(str(unit.get('Bauteile', part_name)))}<br>"
                         "Einzelgeometrie nicht vollständig verfügbar<br>")
            hover = (
                title
                + f"X von hinten: {x0:.0f} bis {x1:.0f} mm<br>"
                + f"Y: {y0:.0f} bis {y1:.0f} mm<br>"
                + f"Z: {z0:.0f} bis {z1:.0f} mm<br>"
                + f"L × B × H: {x1-x0:.0f} × {y1-y0:.0f} × {z1-z0:.0f} mm"
            )
            first_in_group = group not in shown_groups
            for tr in _cuboid(
                x0,x1,y0,y1,z0,z1,color,.96,hover,
                part_name, legendgroup=group, legend_label=group_label,
                showlegend=first_in_group,
            ):
                fig.add_trace(tr)
            # Two opposite side faces: labels sit on the actual element
            # center rather than in a floating callout. Group toggling hides
            # labels, mesh, and outlines together.
            label_x=[(x0+x1)/2.]*2
            label_y=[y0-.5,y1+.5]
            label_z=[(z0+z1)/2.]*2
            if i == len(members)-1:
                label_x.append((x0+x1)/2.)
                label_y.append((y0+y1)/2.)
                label_z.append(z1+.5)
            fig.add_trace(go.Scatter3d(
                x=label_x,y=label_y,z=label_z,
                mode="text", text=[escape(visible_label)]*len(label_x),
                textposition="middle center",
                textfont=dict(size=11,color="#111827"),
                hoverinfo="skip",showlegend=False,legendgroup=group,
                name=visible_label,
            ))
            shown_groups.add(group)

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
               f"vorne {metrics['front_overhang_mm']:.0f} mm"
               "<br><sup>Bunddetails: Einzelmasse, Bauteilnummern und Bund-ID per Maus; "
               "Beschriftung direkt am Element; kleineres unterstes Element mittig. "
               "Bunde über Legende ein-/ausblenden.</sup>"),
        height=720,
        margin=dict(l=0,r=0,b=0,t=75),
        scene=dict(
            xaxis=dict(title="X von hinten nach vorne (mm)",
                       range=[x_left-180,x_right+180]),
            yaxis=dict(title="Y Breite (mm)",range=[-width*.12,width*1.12]),
            zaxis=dict(title="Z Höhe (mm)",range=[-extent,height_max+extent*.35]),
            aspectmode="data",
            camera=dict(eye=dict(x=1.35,y=-1.7,z=.9)),
        ),
        showlegend=True,
        legend=dict(title=dict(text="Bunde / Einzelteile"),
                    groupclick="togglegroup", x=1.01, y=1.0),
    )
    return fig
