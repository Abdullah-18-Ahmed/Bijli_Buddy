from decimal import Decimal

from schemas import Appliance, Household
from services.energy import calculate, marginal_units


def build_budget_plan(household: Household, target: Decimal) -> dict:
    rows, days, rate = household.appliances, household.days, household.rate
    original = calculate(rows, days, rate)["estimated_cost"]
    minimum_rows = [
        row if row.protected else row.model_copy(update={"hours": row.min_hours}) for row in rows
    ]
    minimum = calculate(minimum_rows, days, rate)["estimated_cost"]
    changes = []
    cost = original
    adjustable = sorted(
        (row for row in rows if not row.protected),
        key=lambda row: (-marginal_units(row, days), row.id),
    )
    for row in adjustable:
        hours = row.hours
        marginal = marginal_units(row, days) * rate
        while cost > target and hours > row.min_hours:
            cut = min(Decimal("0.25"), hours - row.min_hours)
            hours -= cut
            cost -= cut * marginal
        if hours != row.hours:
            changes.append({"id": row.id, "original_hours": row.hours, "proposed_hours": hours})
    return {
        "revision": household.revision, "feasible": minimum <= target,
        "original_cost": original, "proposed_cost": cost, "minimum_cost": minimum,
        "shortfall": max(Decimal(0), minimum - target), "changes": changes,
    }


def proposed_appliances(household: Household, plan: dict) -> list[Appliance]:
    hours = {change["id"]: change["proposed_hours"] for change in plan["changes"]}
    return [row.model_copy(update={"hours": hours[row.id]}) if row.id in hours else row
            for row in household.appliances]
