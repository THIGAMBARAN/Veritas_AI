"""Deterministic paper portfolio; no brokerage or execution connections."""

from math import isfinite

from backend.market import COMPANIES

CAPITAL = 1_000_000
POSITION_LIMIT = 0.10
SECTOR_LIMIT = 0.25
DRAWDOWN_LIMIT = 0.08
STRESS = 0.25


def risk(probabilities: dict[str, float], shock: int = 0) -> dict:
    allocations = []
    sectors: dict[str, float] = {}
    for symbol, probability in sorted(probabilities.items(), key=lambda item: -item[1]):
        if symbol not in COMPANIES or not isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("Invalid allocation input")
        sector = COMPANIES[symbol][1]
        remaining = max(0, SECTOR_LIMIT - sectors.get(sector, 0))
        weight = min(POSITION_LIMIT, max(0, (probability - 0.5) * 0.5), remaining)
        if shock:
            weight *= 0.5
        amount = round(weight * CAPITAL, 2)
        sectors[sector] = sectors.get(sector, 0) + weight
        allocations.append(dict(symbol=symbol, sector=sector, amount=amount, weight=amount / CAPITAL))
    invested = sum(p["amount"] for p in allocations)
    defensive = invested * STRESS / CAPITAL >= DRAWDOWN_LIMIT
    if defensive:
        for position in allocations:
            position["amount"] = round(position["amount"] * 0.5, 2)
            position["weight"] = position["amount"] / CAPITAL
        invested = sum(p["amount"] for p in allocations)
    loss = invested * STRESS
    return dict(
        capital=CAPITAL,
        cash=round(CAPITAL - invested, 2),
        positions=allocations,
        stress_loss=round(loss, 2),
        stress_drawdown=loss / CAPITAL,
        drawdown_limit=DRAWDOWN_LIMIT,
        defensive=defensive,
        policy="10% stock / 25% sector cap. Halve exposure when modeled 25% stock loss would exceed the 8% stress threshold. Not actual drawdown tracking.",
    )
