"""Display-only bundle geometry; never feed these rows back into planning."""

import math
import re

import pandas as pd


def _numbers(value, count):
    try:
        values = [float(v) for v in str(value).split("|")]
    except (TypeError, ValueError):
        return None
    if len(values) != count or any(not math.isfinite(v) or v <= 0 for v in values):
        return None
    return values


def _bottom_offsets(lengths, widths):
    return _member_offsets(lengths, widths, len(lengths)-1)


def _member_offsets(lengths, widths, index):
    """If the bottom is smaller, all members share the envelope's centre."""
    if len(lengths) < 2 or not (
        lengths[-1] < max(lengths) - .01 or widths[-1] < max(widths) - .01
    ):
        return 0., 0.
    return ((max(lengths)-lengths[index])/2.,
            (max(widths)-widths[index])/2.)


def expand_bundle_display_rows(rows, *, center_bottom=False):
    """Draw real member sizes at the bundle origin, top-to-bottom as in BSD.

    With center_bottom enabled, when an upright bundle's bottom member
    is shorter or narrower, every member shares the envelope centre in X/Y.
    Other bundles and rotated bundles retain their existing arrangement. Missing/inconsistent metadata keeps the existing envelope
    rather than inventing dimensions. Only the configured *internal* spacing is
    respected; the inter-bundle spacer is never inserted between members.
    """
    drawn = []
    for _, row in rows.iterrows():
        if str(row.get("Typ", "")) != "Bund":
            drawn.append(row.to_dict())
            continue
        try:
            count = int(row.get("Anzahl_Bauteile", 0))
            lengths = _numbers(row.get("Einzellängen_mm", ""), count)
            widths = _numbers(row.get("Einzelbreiten_mm", ""), count)
            heights = _numbers(row.get("Einzelhöhen_mm", ""), count)
            rotation = float(row.get("Drehung", 0) or 0)
            spacing = float(row.get("Einlage_allgemein_mm", 0) or 0)
            if count < 1 or None in (lengths, widths, heights):
                raise ValueError("Missing member dimensions")
            if rotation not in (0, 90) or not math.isfinite(spacing) or spacing < 0:
                raise ValueError("Unsupported orientation/spacing")
            stacked = sum(heights) + (count - 1) * spacing
            expected = (max(lengths), stacked, max(widths)) if rotation == 90 else (
                max(lengths), max(widths), stacked
            )
            if any(abs(float(row[key]) - size) > 0.2 for key, size in zip(
                ("Länge_mm", "Breite_mm", "Höhe_mm"), expected
            )):
                raise ValueError("Member geometry does not match envelope")
        except (TypeError, ValueError, OverflowError):
            drawn.append(row.to_dict())
            continue

        labels = str(row.get("Ansicht_Liste", "")).split("|")
        if len(labels) != count or not all(labels):
            labels = str(row.get("Bauteile_Liste", "")).split("|")
        if len(labels) != count:
            labels = [str(row.get("Einheit_ID", ""))] * count
        part_ids = str(row.get("Bauteile_Liste", "")).split("|")
        if len(part_ids) != count or not all(part_ids):
            part_ids = labels
        cursor = 0.0
        for index in reversed(range(count)):
            member = row.to_dict()
            label = labels[index]
            member.update({
                "Typ": "Bauteil",
                "Anzahl_Bauteile": 1,
                "Ansicht_Label": label,
                "Ansicht_Liste": label,
                "Bauteile": part_ids[index] if center_bottom else label,
                "Bauteile_Liste": part_ids[index] if center_bottom else label,
                "Länge_mm": lengths[index],
                "Breite_mm": heights[index] if rotation == 90 else widths[index],
                "Höhe_mm": widths[index] if rotation == 90 else heights[index],
            })
            axis = "Y_mm" if rotation == 90 else "Z_mm"
            member[axis] = float(row[axis]) + cursor
            if center_bottom and rotation == 0 and count > 1:
                # Common X/Y centre for the entire affected bundle.
                dx, dy = _member_offsets(lengths, widths, index)
                member["X_mm"] = float(row["X_mm"]) + dx
                member["Y_mm"] = float(row["Y_mm"]) + dy
            drawn.append(member)
            cursor += heights[index] + spacing
    return pd.DataFrame(drawn, columns=rows.columns).reset_index(drop=True)


def bundle_spacer_pdf_note(value):
    """Describe the configured inter-bundle spacer without a fixed 40-mm claim."""
    try:
        height = float(value)
    except (TypeError, ValueError):
        height = float("nan")
    if not math.isfinite(height):
        return "Hinweis: Bundeinlagen / Lagenholz gemäss Einstellung zwischen den Bunden einlegen."
    if height <= 0:
        return "Hinweis: Keine Bundeinlage zwischen den Bunden eingestellt."
    return f"Hinweis: Einlage {height:g} mm / Lagenholz zwischen den Bunden einlegen."


def compact_bundle_label(unit_id):
    raw = str(unit_id or "").strip()
    match = re.fullmatch(r"B0*(\d+)", raw, flags=re.IGNORECASE)
    return f"B{int(match.group(1))}" if match else raw


def member_contact_faces(row):
    """Actual bottom/top member rectangles of an upright, valid bundle.

    Return (bottom, top, centered) for a bundle; otherwise original envelope.
    The middle position is deterministic from saved member dimensions.
    """
    def rect(r):
        x, y = float(r["X_mm"]), float(r["Y_mm"])
        return x, x + float(r["Länge_mm"]), y, y + float(r["Breite_mm"])
    envelope = rect(row)
    if str(row.get("Typ", "")) != "Bund":
        return envelope, envelope, False
    try:
        if float(row.get("Drehung", 0) or 0) != 0:
            return envelope, envelope, False
        n = int(row.get("Anzahl_Bauteile", 0))
        lengths = _numbers(row.get("Einzellängen_mm", ""), n)
        widths = _numbers(row.get("Einzelbreiten_mm", ""), n)
        heights = _numbers(row.get("Einzelhöhen_mm", ""), n)
        spacing = float(row.get("Einlage_allgemein_mm", 0) or 0)
        if n < 2 or None in (lengths, widths, heights) or not math.isfinite(spacing) or spacing < 0:
            return envelope, envelope, False
        if any(abs(float(row[key])-size)>.2 for key,size in zip(
            ("Länge_mm","Breite_mm","Höhe_mm"),
            (max(lengths),max(widths),sum(heights)+(n-1)*spacing)
        )):
            return envelope, envelope, False
        x,y=float(row["X_mm"]),float(row["Y_mm"])
        dx,dy=_bottom_offsets(lengths,widths)
        bottom=(x+dx,x+dx+lengths[-1],y+dy,y+dy+widths[-1])
        tx,ty=_member_offsets(lengths,widths,0)
        top=(x+tx,x+tx+lengths[0],y+ty,y+ty+widths[0])
        return bottom, top, dx>.01 or dy>.01
    except (TypeError, ValueError, KeyError, OverflowError):
        return envelope, envelope, False
