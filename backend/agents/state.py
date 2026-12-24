from datetime import date as Date, datetime
from typing import Literal, TypedDict

from pydantic import Field

from schemas import Appliance, Household, Language, Model, Number, RecentMessage, Window

IntentKind = Literal["outage", "reminder", "estimate", "compare", "savings", "simulation", "budget", "planning"]


class Intent(Model):
    kind: IntentKind
    date: Date | None = None
    area: str | None = None
    budget: Number | None = Field(default=None, ge=0)
    hours_by_id: dict[str, Number] | None = None
    period: str | None = None
    enabled: bool | None = None
    lead_min: Literal[5, 15, 30] | None = None
    extra_windows: list[Window] | None = None
    task_id: str | None = None
    days: int | None = Field(default=None, ge=1, le=31)
    rate: Number | None = Field(default=None, gt=0)
    appliances: list[Appliance] | None = None


class IntentBatch(Model):
    intents: list[Intent] = Field(max_length=8)


class VisionFields(Model):
    period: str | None
    units: float | None
    total: float | None
    energy_charge: float | None
    taxes: float | None
    adjustments: float | None


class GraphState(TypedDict, total=False):
    message: str
    language: Language
    recent_messages: list[RecentMessage]
    now: datetime
    household: Household
    schedules: dict
    bills: list
    pending: list[str]
    intents: list[Intent]
    cards: list[dict]
    actions: list[dict]
    trace: list[dict]
    warnings: list[str]
    mode: str
    answer: str
