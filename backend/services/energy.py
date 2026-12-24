from decimal import Decimal

from schemas import Appliance


def marginal_units(row: Appliance, days: int) -> Decimal:
    return row.watts * row.quantity * days / 1000


def calculate(rows: list[Appliance], days: int, rate: Decimal) -> dict:
    items = []
    for row in rows:
        units = marginal_units(row, days) * row.hours
        items.append({"id": row.id, "units": units, "cost": units * rate})
    return {
        "monthly_units": sum((item["units"] for item in items), Decimal(0)),
        "estimated_cost": sum((item["cost"] for item in items), Decimal(0)),
        "items": items,
        "assumptions": {"days": days, "rate": rate, "pricing": "flat_energy_only"},
    }


def rank_savings(rows: list[Appliance], days: int, rate: Decimal) -> list[dict]:
    savings = []
    for row in rows:
        cut = min(Decimal(1), row.hours - row.min_hours)
        if not row.protected and cut > 0:
            units = marginal_units(row, days) * cut
            savings.append({"id": row.id, "hours_cut": cut, "units_saved": units, "money_saved": units * rate})
    return sorted(savings, key=lambda item: (-item["money_saved"], item["id"]))


def simulate(rows: list[Appliance], days: int, rate: Decimal, hours_by_id: dict[str, Decimal]) -> dict:
    from services.household import DomainError

    unknown = hours_by_id.keys() - {row.id for row in rows}
    if unknown:
        raise DomainError(404, "unknown_appliance", "An appliance in the preview no longer exists.")
    updated = []
    for row in rows:
        hours = hours_by_id.get(row.id, row.hours)
        if not row.min_hours <= hours <= 24:
            raise DomainError(422, "validation_error", f"Check the preview hours for {row.name}.")
        updated.append(row.model_copy(update={"hours": hours}))
    before = calculate(rows, days, rate)
    after = calculate(updated, days, rate)
    return {"before": before, "after": after, "delta_cost": after["estimated_cost"] - before["estimated_cost"]}
