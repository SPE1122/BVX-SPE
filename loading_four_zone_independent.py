"""Unabhängiger Vier-Zonen-Lademodus, ohne klassische Variantenbewertung.

Die vier Stellbereiche sind eine eigene primäre Suchstrategie. Gemeinsame
Grundlagen sind ausschliesslich Bauteile/Pritschen und die physische
Auflage-, Gewichts-, Kollisions- und Reihenfolgenprüfung.
"""
from __future__ import annotations

import pandas as pd
from loading_four_zone_seed import try_four_zone_short_base
from loading_shelf_search import _respects_order

_HELPERS = frozenset({"Unterbau", "Kantholz", "Bundeinlage", "Einlage", "Lagenholz"})


def calculate_four_zone_independent(
    physical_units: pd.DataFrame,
    platform: pd.Series,
    *,
    init_platform_state, can_place_stable, commit_place,
    find_geometry_conflicts, support_chain_issues, physical_conflicts,
    recompute_summary, load_quality,
    base_default: float, layer_default: float, gap_default: float,
    min_support_ratio: float, prefer_support_quality: bool,
    prevent_wide_on_narrow: bool,
    max_unsupported_length_mm: float, max_unsupported_side_mm: float,
    max_unsupported_length_percent: float, max_unsupported_side_percent: float,
):
    """Returns placement, summary and a factual explanation of its decision."""
    empty = pd.DataFrame()
    if physical_units is None or physical_units.empty:
        return empty, empty, "Keine Bauteile vorhanden"
    records = [row for _, row in physical_units.iterrows()]
    wanted = sorted(str(row["Einheit_ID"]) for row in records)
    ranks = {str(row["Einheit_ID"]): i for i, row in enumerate(records)}
    platform_df = pd.DataFrame([platform])

    def validate(candidate):
        if candidate is None or candidate.empty or "Typ" not in candidate.columns:
            return False
        real = candidate.loc[~candidate["Typ"].astype(str).isin(_HELPERS)]
        if sorted(real["Einheit_ID"].astype(str).tolist()) != wanted:
            return False
        if not _respects_order(real, ranks):
            return False
        return (
            find_geometry_conflicts(candidate, platform_df).empty
            and support_chain_issues(candidate, platform_df).empty
            and physical_conflicts(candidate).empty
        )

    candidate, reason = try_four_zone_short_base(
        records, platform,
        init_platform_state=init_platform_state,
        can_place_stable=can_place_stable, commit_place=commit_place,
        validate=validate, quality=load_quality,
        base_default=base_default, layer_default=layer_default,
        gap_default=gap_default,
        min_support_ratio=min_support_ratio,
        prefer_support_quality=prefer_support_quality,
        prevent_wide_on_narrow=prevent_wide_on_narrow,
        max_unsupported_length_mm=max_unsupported_length_mm,
        max_unsupported_side_mm=max_unsupported_side_mm,
        max_unsupported_length_percent=max_unsupported_length_percent,
        max_unsupported_side_percent=max_unsupported_side_percent,
    )
    if candidate.empty or not validate(candidate):
        return empty, empty, "Vier-Zonen-Suche: " + str(reason)
    summary = recompute_summary(candidate, platform_df)
    candidate.attrs["four_zone_independent"] = True
    return candidate, summary, "Vier-Zonen-Plan direkt übernommen (geprüft)"
