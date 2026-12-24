from decimal import Decimal

import pytest


def test_energy_example_and_savings(client):
    household = client.get("/api/household").json()
    single = client.post("/api/calculate-bill", json={"appliances": [household["appliances"][0]], "days": 30, "rate": 45})
    assert single.json()["monthly_units"] == 225
    assert single.json()["estimated_cost"] == 10125
    total = client.post("/api/calculate-bill", json={}).json()
    assert (total["monthly_units"], total["estimated_cost"]) == (315, 14175)
    assert client.post("/api/calculate-bill", json={"appliances": []}).json()["estimated_cost"] == 0
    savings = client.post("/api/savings", json={}).json()
    assert [(item["id"], item["money_saved"]) for item in savings] == [("ac", 2025), ("fan", 202.5)]


@pytest.mark.parametrize(("budget", "cost", "shortfall", "hours"), [
    (9000, 8606.25, 0, 2.25), (6000, 7290, 1290, 2), (15000, 14175, 0, None),
    (0, 7290, 7290, 2),
])
def test_budget_cases(client, budget, cost, shortfall, hours):
    before = client.get("/api/household").json()
    result = client.post("/api/budget-plan", json={"budget": budget}).json()
    assert result["minimum_cost"] == 7290
    assert result["proposed_cost"] == cost
    assert result["shortfall"] == shortfall
    assert (result["changes"][0]["proposed_hours"] if result["changes"] else None) == hours
    assert all(row["id"] != "fridge" for row in result["changes"])
    assert client.get("/api/household").json() == before


def test_simulation_keeps_saved_inputs(client):
    result = client.post("/api/simulate", json={"hours_by_id": {"ac": 3}}).json()
    assert result["after"]["estimated_cost"] == 10125
    assert result["delta_cost"] == -4050
    assert client.get("/api/household").json()["appliances"][0]["hours"] == 5
    assert client.post("/api/simulate", json={"hours_by_id": {"ac": 1}}).status_code == 422
    assert client.post("/api/simulate", json={"hours_by_id": {"missing": 3}}).status_code == 404


def test_decimal_math_and_ranking_tie():
    from schemas import Appliance
    from services.energy import calculate, rank_savings

    first = Appliance(id="a", name="First", watts=Decimal("12.4"), quantity=2,
                      hours=Decimal("1.125"), min_hours=1, protected=False)
    second = first.model_copy(update={"id": "b"})
    result = calculate([first, second], 30, Decimal("45.25"))
    assert result["monthly_units"] == Decimal("1.6740")
    assert result["estimated_cost"] == Decimal("75.74850")
    assert [row["id"] for row in rank_savings([second, first], 30, Decimal(45))] == ["a", "b"]
