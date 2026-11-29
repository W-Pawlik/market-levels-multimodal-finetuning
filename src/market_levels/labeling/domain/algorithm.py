"""Wyznaczanie poziomów wsparcia i oporu z ekstremów OHLC."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, localcontext
from dataclasses import asdict
from statistics import median

from ...core.ohlc.model import Candle
from ...core.ohlc.validation import validate_values
from .models import Extremum, Group, CENT, LabelResult
from ...core.numeric.atr import DECIMAL_CONTEXT, true_ranges, wilder_atr


def find_extrema(candles: list[Candle]) -> tuple[Extremum, ...]:
    result = []
    for i in range(3, len(candles)-3):
        neighbors = candles[i-3:i] + candles[i+1:i+4]
        for kind, field in (("H", "high"), ("L", "low")):
            price = getattr(candles[i], field)
            if all((price > getattr(c, field) if kind == "H" else price < getattr(c, field)) for c in neighbors):
                result.append(Extremum(i, price, kind))
    return tuple(result)


def price_groups(extrema: tuple[Extremum, ...], delta: Decimal) -> list[tuple[Extremum, ...]]:
    groups: list[list[Extremum]] = []
    for item in sorted(extrema, key=lambda e: (e.price, e.index, e.kind)):
        if not groups or item.price-groups[-1][0].price > delta:
            groups.append([])
        groups[-1].append(item)
    return [tuple(group) for group in groups]


def independent_reactions(extrema: tuple[Extremum, ...], level: Decimal):
    """Priorytet H: cena−mediana, L: mediana−cena; remis: późniejsza, H przed L."""
    ordered = sorted(extrema, key=lambda e: (-(e.price-level if e.kind == "H" else level-e.price),
                                             -e.index, e.kind))
    kept, suppressed = [], []
    for item in ordered:
        blocker = next((e for e in kept if abs(e.index-item.index) < 5), None)
        if blocker is None:
            kept.append(item)
        else:
            suppressed.append({"extremum": asdict(item), "blocked_by": asdict(blocker),
                               "reason": "distance_less_than_5"})
    return tuple(sorted(kept, key=lambda e: (e.index, e.kind))), tuple(suppressed)


def rank_groups(groups: list[Group], last_close: Decimal) -> list[Group]:
    return sorted(groups, key=lambda g: (-len(g.reactions), -max(e.index for e in g.reactions),
                                        abs(g.level-last_close), g.level, g.id))


def select_groups(groups: list[Group], last_close: Decimal):
    selected, collisions = {"supports": [], "resistances": []}, []
    # Kolizje są rozstrzygane w kolejności rankingu, przed limitem trzech.
    seen = {}
    for group in rank_groups([g for g in groups if not g.reason], last_close):
        rounded = group.level.quantize(CENT, rounding=ROUND_HALF_UP)
        if rounded in seen:
            collisions.append({"side": group.side, "rounded_price": str(rounded),
                               "kept_group": seen[rounded], "discarded_group": group.id})
        elif len(selected[group.side]) < 3:
            seen[rounded] = group.id
            selected[group.side].append(group)
    return {side: tuple(kept) for side, kept in selected.items()}, tuple(collisions)


def label_window(candles: list[Candle]) -> LabelResult:
    if len(candles) != 120:
        raise ValueError("Etykietowanie wymaga dokładnie 120 świec")
    if any(not isinstance(getattr(c, k), Decimal) for c in candles for k in ("open", "high", "low", "close")):
        raise ValueError("Ceny muszą mieć typ Decimal")
    if validate_values(candles)["missing_total"]:
        raise ValueError("Wymagane kolejne świece 4h bez luk")
    with localcontext(DECIMAL_CONTEXT):
        tr = true_ranges(candles)
        atr = wilder_atr(tr)
        delta, last = atr[-1]/2, candles[-1].close
        extrema = find_extrema(candles)
        groups = []
        for identifier, members in enumerate(price_groups(extrema, delta)):
            level = median([e.price for e in members])
            reactions, suppressed = independent_reactions(members, level)
            side = "supports" if level < last else "resistances"
            reason = ("fewer_than_2_reactions" if len(reactions) < 2 else
                      "within_delta_of_close" if abs(level-last) <= delta else "")
            groups.append(Group(identifier, level, members, reactions, suppressed, side, reason))
        selected, collisions = select_groups(groups, last)
        chosen = {g.id for side in selected.values() for g in side}
        collided = {c["discarded_group"] for c in collisions}
        diagnosed = tuple(Group(g.id, g.level, g.extrema, g.reactions, g.suppressed, g.side,
                               g.reason or ("" if g.id in chosen else
                                            "rounding_collision" if g.id in collided else "ranking_limit")) for g in groups)
        return LabelResult(tr, atr, delta, last, extrema, diagnosed,
                           selected["supports"], selected["resistances"], collisions)
