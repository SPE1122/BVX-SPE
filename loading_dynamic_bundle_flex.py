"""Optional whole-bundle order search for dynamic longitudinal loading.

The existing UI slider 'Bund-Reihenfolge lockern %' remains the ONLY switch:
0% means the established strict sequence; a positive value admits a bounded
lookahead over whole Bund units. Single parts are never rearranged relative
to each other, no bundle is split, and the final load must satisfy the
ORIGINAL installation/unloading order (not the trial order).
"""
from __future__ import annotations

import pandas as pd
from loading_shelf_search import _respects_order


def bundle_order_candidates(physical_units: pd.DataFrame, percent: float):
    if physical_units is None or physical_units.empty:
        return []
    pct=max(0.,min(100.,float(percent or 0.)))
    records=[dict(row) for _,row in physical_units.iterrows()]
    if pct<=0. or sum(str(row.get("Typ"))=="Bund" for row in records)<2:
        return []
    lookahead=max(2,int(round(1.+20.*pct/100.)))
    results=[]
    seen={tuple(str(r["Einheit_ID"]) for r in records)}
    for mode in ("long_first","low_first","balanced"):
        pending=[dict(r) for r in records]
        selected=[]
        while pending:
            current=pending[0]
            if str(current.get("Typ"))!="Bund":
                selected.append(pending.pop(0))
                continue
            candidates=[
                (idx,row) for idx,row in enumerate(pending[:lookahead])
                if str(row.get("Typ"))=="Bund"
            ]
            if mode=="long_first":
                target=max(candidates,key=lambda pair:(
                    float(pair[1]["Länge_mm"]),
                    -float(pair[1]["Höhe_mm"]),-pair[0],
                ))[0]
            elif mode=="low_first":
                target=min(candidates,key=lambda pair:(
                    float(pair[1]["Höhe_mm"]),
                    -float(pair[1]["Länge_mm"]),pair[0],
                ))[0]
            else:
                target=max(candidates,key=lambda pair:(
                    float(pair[1]["Länge_mm"])/max(
                        1.,float(pair[1]["Höhe_mm"])),
                    -pair[0],
                ))[0]
            selected.append(pending.pop(target))
        signature=tuple(str(r["Einheit_ID"]) for r in selected)
        if signature not in seen:
            seen.add(signature)
            results.append(pd.DataFrame(selected))
    return results


def try_dynamic_bundle_order_flex(
    physical_units, platform, *,
    percent, calculate, calculate_kwargs,
    geometry, support_chain, physical, recompute_summary,
):
    """Find fully validated alternative packings, or leave main candidate alone.

    Used only in the development-only dynamic Bund branch and only when the
    user explicitly chooses a positive percentage. No invisible fallback to
    standard or independent modes occurs.
    """
    if percent<=0. or physical_units is None or physical_units.empty:
        return pd.DataFrame(),pd.DataFrame(),""
    original_ranks={
        str(row["Einheit_ID"]):idx
        for idx,(_,row) in enumerate(physical_units.iterrows())
    }
    expected=sorted(original_ranks)
    chosen=None
    for order in bundle_order_candidates(physical_units,percent):
        trial,summary,reason=calculate(order,platform,**calculate_kwargs)
        if trial is None or trial.empty:
            continue
        real=trial[trial["Typ"].astype(str).isin(["Bund","Bauteil"])]
        if sorted(real["Einheit_ID"].astype(str))!=expected:
            continue
        if not _respects_order(real,original_ranks):
            continue
        deck=pd.DataFrame([platform])
        if (
            not geometry(trial,deck).empty
            or not support_chain(trial,deck).empty
            or not physical(trial).empty
        ):
            continue
        load_height=float((real["Z_mm"]+real["Höhe_mm"]).max())
        score=(load_height,round(float(real["X_mm"].min()),1))
        if chosen is None or score<chosen[0]:
            chosen=(score,trial,summary)
    if chosen is None:
        return pd.DataFrame(),pd.DataFrame(),""
    return chosen[1],chosen[2],(
        f"Dynamische Bund-Reihenfolge lockern {float(percent):g}%: "
        "vollständige, sicher geprüfte Umordnung ganzer Bunde"
    )
