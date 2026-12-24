from datetime import date as Date

from langchain_core.tools import StructuredTool

from schemas import (
    BudgetRequest, EstimateRequest, Identifier, Model, Name, Period,
    ReminderSettings, ScheduleRequest, SimulateRequest,
)
from services import bills, budget, energy, outages, planner
from services.household import DomainError
from services.reminders import desired_events


class OutageArgs(Model):
    area: Name | None = None
    date: Date | None = None


class BillArgs(Model):
    period: Period | None = None


class PlanArgs(ScheduleRequest):
    task_id: Identifier | None = None


def build_tools(state) -> dict[str, StructuredTool]:
    household = state["household"]
    now = state["now"]
    schedules = state["schedules"]
    history = state["bills"]

    def lookup_outages(area=None, date=None):
        area = area or household.area
        match = next((value for name, value in schedules.items() if name.casefold() == area.casefold()), None)
        if match is None:
            raise DomainError(404, "unknown_area", "Choose a known area in Outages.")
        return outages.get_day(*match, date or now.date(), now)

    def propose_reminders(enabled, lead_min):
        _, windows = schedules[household.area]
        events = desired_events(now, windows, lead_min) if enabled else {}
        return {"enabled": enabled, "lead_min": lead_min, "next_due_at": min(events.values(), default=None)}

    def estimate_energy(appliances=None, days=None, rate=None):
        return energy.calculate(household.appliances if appliances is None else appliances,
                                days if days is not None else household.days,
                                rate if rate is not None else household.rate)

    def compare_bills(period=None):
        current = next((row for row in history if period is None or row.period == period), None)
        return bills.compare_periods(current, history) if current else None

    def rank_savings():
        return energy.rank_savings(household.appliances, household.days, household.rate)

    def simulate_usage(hours_by_id):
        return energy.simulate(household.appliances, household.days, household.rate, hours_by_id)

    def plan_budget(budget: object):
        return build_budget(household, budget)

    def plan_tasks(date, extra_windows=None, previous_slots=None, task_id=None):
        tasks = household.tasks
        if task_id and not any(task.id == task_id for task in tasks):
            raise DomainError(404, "unknown_task", "Choose a saved task in Daily plan.")
        source, windows = schedules[household.area]
        baseline = previous_slots
        if extra_windows and not baseline:
            baseline = planner.plan_day(tasks, date, source, windows, now)["slots"]
        return planner.plan_day(tasks, date, source, windows, now, extra_windows, baseline)

    definitions = (
        (lookup_outages, OutageArgs, "Read a known area's scheduled outages."),
        (propose_reminders, ReminderSettings, "Preview reminder settings without saving them."),
        (estimate_energy, EstimateRequest, "Calculate modeled household electricity cost."),
        (compare_bills, BillArgs, "Compare confirmed billing periods."),
        (rank_savings, Model, "Rank estimated appliance savings."),
        (simulate_usage, SimulateRequest, "Compare temporary usage changes."),
        (plan_budget, BudgetRequest, "Propose daily hours for a budget target."),
        (plan_tasks, PlanArgs, "Plan saved household tasks around supplied outage windows."),
    )
    return {function.__name__: StructuredTool.from_function(
        function, args_schema=schema, description=description
    ) for function, schema, description in definitions}


build_budget = budget.build_budget_plan
