"""Geometric tipping screen for statically determinate, vertical load chains.

This is an additional rejection criterion, not a structural/lifting certificate.
Multiple independent bearings and explicit spacer/support constructions still
require the existing contact checks; their force distribution is not assumed.
"""
from __future__ import annotations

import math
from pdf_bundle_display import member_contact_faces

HELPERS = {"Unterbau", "Kantholz", "Bundeinlage", "Einlage", "Lagenholz"}


def _intersection(a, b):
    r = max(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), min(a[3], b[3])
    return r if r[1]-r[0] > .1 and r[3]-r[2] > .1 else None


def _number(value, default=0.):
    try:
        n = float(value)
        return n if math.isfinite(n) else default
    except (ValueError, TypeError):
        return default


def resultant_issues(rows, deck, *, unloading=True):
    """Return offending unit/centre/contact tuples, including removal stages.

    A whole bundle is handled as one unloading unit. Its actual member faces
    are used for bearing. For multiple bearings no reaction split is invented.
    """
    if hasattr(rows, "to_dict"):
        rows = rows.to_dict("records")
    nodes = []
    for row in rows:
        z, h = _number(row.get("Z_mm")), _number(row.get("Höhe_mm"))
        if h <= 0:
            continue
        bottom, top, _ = member_contact_faces(row)
        x, y = _number(row.get("X_mm")), _number(row.get("Y_mm"))
        nodes.append((row, z, z+h, bottom, top, _number(row.get("Gewicht_kg")),
                      x+_number(row.get("Länge_mm"))/2, y+_number(row.get("Breite_mm"))/2))
    n = len(nodes)
    base = _number(deck.get("Kantholz_erste_Lage_mm", deck.get("base_wood_height", 80)))
    back = _number(deck.get("Überhang_hinten_mm"))
    floor = (back, back+_number(deck.get("Länge_mm")), 0., _number(deck.get("Breite_mm")))
    supports = []
    helper = [str(a[0].get("Typ")) in HELPERS for a in nodes]
    for i, (row, z, _, bottom, _, *_rest) in enumerate(nodes):
        if z <= base+1 and not helper[i]:
            rect = _intersection(bottom, floor)
            supports.append([(-1, rect)] if rect else [])
            continue
        contacts = []
        for j, (lower, lz, ltop, _, top, *_other) in enumerate(nodes):
            if i == j or ltop > z+1 or lz >= z-.1:
                continue
            gap = z-ltop
            bundle = row.get("Typ") == "Bund" or lower.get("Typ") == "Bund"
            spacer = _number(row.get("Einlage_unten_mm"))
            if spacer <= 0:
                key = "Einlage_zwischen_Lagen_mm" if bundle else "Einlage_allgemein_mm"
                spacer = _number(deck.get(key, deck.get("layer_spacer_height" if bundle else "general_spacer_height", 0)))
            if abs(gap) > 1 and (helper[i] or abs(gap-spacer)>1):
                continue
            rect = _intersection(bottom, top)
            if rect:
                contacts.append((j, rect))
        supports.append(contacts)
    # A short unit wholly on the unsupported extension of its sole
    # carrier is rejected even if another independent load happens to
    # counterbalance it. That load may be removed during unloading.
    for i, bearings in enumerate(supports):
        if helper[i] or len(bearings) != 1:
            continue
        j, upper_contact = bearings[0]
        if j < 0 or helper[j] or len(supports[j]) != 1:
            continue
        _, lower_contact = supports[j][0]
        if not _intersection(upper_contact, lower_contact):
            return [(str(nodes[i][0].get("Einheit_ID")), "freier Überhang",
                     nodes[i][6], nodes[i][7], lower_contact)]

    descending = sorted(range(n), key=lambda i: nodes[i][1], reverse=True)
    real = [i for i in descending if not helper[i]]
    ranks = sorted({_number(nodes[i][0].get("Logische_Reihenfolge_im_Block")) for i in real})
    stages = [None] + (ranks[:-1] if unloading and ranks and ranks[0]>0 else [])
    issues = []
    for rank in stages:
        active = {i for i in real if rank is None or _number(nodes[i][0].get("Logische_Reihenfolge_im_Block"))>rank}
        # Explicit helper rows remain in place for this geometric screen.
        active.update(i for i in descending if helper[i])
        force = [[a[5], a[5]*a[6], a[5]*a[7]] for a in nodes]
        unknown = set()
        for i in descending:
            if i not in active:
                continue
            bearings = [(j,r) for j,r in supports[i] if j == -1 or j in active]
            if len(bearings) != 1:
                # Unknown reactions can change the downstream resultant.
                unknown.update(j for j,_ in bearings if j>=0)
                continue
            j, rect = bearings[0]
            mass, mx, my = force[i]
            if i not in unknown and mass > 0 and rect:
                cx, cy = mx/mass, my/mass
                if not (rect[0]-.1 <= cx <= rect[1]+.1 and rect[2]-.1 <= cy <= rect[3]+.1):
                    issues.append((str(nodes[i][0].get("Einheit_ID")), rank, cx, cy, rect))
                    return issues
            if j >= 0:
                if i in unknown:
                    unknown.add(j)
                else:
                    for k in range(3):
                        force[j][k] += force[i][k]
    return issues


def candidate_resultant_ok(state, unit, x, y, z, length, width, height, weight):
    """Screen only after the ordinary geometric placement check succeeded."""
    candidate = dict(unit)
    candidate.update(X_mm=x, Y_mm=y, Z_mm=z, Länge_mm=length, Breite_mm=width,
                     Höhe_mm=height, Gewicht_kg=weight)
    return not resultant_issues([*state["placements"], candidate], state, unloading=False)
