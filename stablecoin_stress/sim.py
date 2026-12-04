"""Hour-by-hour redemption run against a reserve portfolio.

Each reserve asset has an amount, the hours it takes to turn into cash
(settle_hours) and a fire-sale haircut that applies when it must be sold early,
scaled by the scenario's market stress. Redemptions are paid at par from cash
first, then from assets in order of liquidity. A sale started at hour h pays
out at h + settle_hours. The run fails if redemptions due cannot be paid that
hour. Losses from haircuts reduce the backing of tokens still outstanding.

This is a transparent liquidity model in the spirit of bank liquidity coverage
tests, not a forecast; every number comes from the user's input."""
from __future__ import annotations
from typing import Dict, List


def outflows(supply: float, scen: Dict) -> List[float]:
    """Redemption demand per hour. Either an explicit list of fractions per hour,
    or total_fraction spread over hours (front-loaded with 'shape': 'front')."""
    if "hourly_fractions" in scen:
        return [supply * f for f in scen["hourly_fractions"]]
    h, total = scen["hours"], scen["total_fraction"]
    if scen.get("shape") == "front":
        w = [h - i for i in range(h)]
    else:
        w = [1] * h
    s = sum(w)
    return [supply * total * x / s for x in w]


def run(reserves: Dict, scen: Dict) -> Dict:
    supply = reserves["supply"]
    assets = sorted([dict(a) for a in reserves["assets"]], key=lambda a: a.get("settle_hours", 0))
    stress = scen.get("haircut_multiplier", 1.0)
    cash = sum(a["amount"] for a in assets if a.get("settle_hours", 0) == 0)
    assets = [a for a in assets if a.get("settle_hours", 0) > 0]
    pending: Dict[int, float] = {}
    demand = outflows(supply, scen)
    paid = loss = 0.0
    outstanding = supply
    fail_hour = None
    timeline = []
    for h, d in enumerate(demand):
        cash += pending.pop(h, 0.0)
        # The issuer sees today's redemption rate and assumes it continues: for each asset,
        # it sells enough now so that cash arriving by h + settle_hours covers projected demand.
        for a in assets:
            if a["amount"] <= 0:
                continue
            s_h = a["settle_hours"]
            projected = d * (s_h + 1)
            landing = cash + sum(v for t, v in pending.items() if t <= h + s_h)
            # assets that settle faster and are still unsold can cover this window later, so use them first
            faster = sum(b["amount"] * (1 - min(0.99, b.get("haircut", 0.0) * stress))
                         for b in assets if b is not a and b["settle_hours"] <= s_h and b["amount"] > 0
                         and assets.index(b) < assets.index(a))
            need = projected - landing - faster
            if need <= 0:
                continue
            hc = min(0.99, a.get("haircut", 0.0) * stress)
            face = min(a["amount"], need / (1 - hc))
            a["amount"] -= face
            proceeds = face * (1 - hc)
            loss += face - proceeds
            pending[h + s_h] = pending.get(h + s_h, 0.0) + proceeds
        pay = min(cash, d)
        cash -= pay; paid += pay; outstanding -= pay
        short = d - pay
        if short > 1e-9 and fail_hour is None:
            fail_hour = h
        timeline.append({"hour": h, "demand": d, "paid": pay, "shortfall": short, "cash_after": cash})
    remaining = cash + sum(pending.values()) + sum(a["amount"] for a in assets)
    return {"scenario": scen.get("name", "scenario"), "demand_total": sum(demand), "paid": paid,
            "first_shortfall_hour": fail_hour, "survived": fail_hour is None, "fire_sale_loss": loss,
            "backing_ratio_after": (remaining / outstanding) if outstanding > 0 else float("inf"), "timeline": timeline}


def coverage(reserves: Dict, within_hours: int) -> float:
    """Share of supply payable from assets that settle within the horizon (no haircuts)."""
    liquid = sum(a["amount"] for a in reserves["assets"] if a.get("settle_hours", 0) <= within_hours)
    return liquid / reserves["supply"]
