from datetime import date
from decimal import Decimal
import math
from typing import Annotated, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    StrictBool,
    StrictInt,
    StringConstraints,
    field_validator,
    model_validator,
)


def decimal_number(value: object) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError("Enter a number.")
    number = Decimal(str(value))
    if not number.is_finite() or not math.isfinite(float(number)):
        raise ValueError("Enter a finite number.")
    return number


Number = Annotated[
    Decimal, BeforeValidator(decimal_number), PlainSerializer(float, when_used="json")
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Language = Literal["en", "ur", "roman_ur"]
LocalTime = Annotated[str, StringConstraints(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")]
DayEnd = Annotated[str, StringConstraints(pattern=r"^(?:(?:[01][0-9]|2[0-3]):[0-5][0-9]|24:00)$")]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Preset(Model):
    id: Identifier
    name: Name
    watts: Number = Field(gt=0)


class Appliance(Preset):
    quantity: StrictInt = Field(gt=0)
    hours: Number = Field(ge=0, le=24)
    min_hours: Number = Field(ge=0, le=24)
    protected: StrictBool

    @field_validator("min_hours")
    @classmethod
    def validate_minimum(cls, value: Decimal, info) -> Decimal:
        if "hours" in info.data and value > info.data["hours"]:
            raise ValueError("Minimum hours cannot exceed daily hours.")
        return value


def minutes(value: str) -> int:
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)


def wall_time(value: int) -> str:
    hours, minutes = divmod(value, 60)
    return f"{hours:02}:{minutes:02}"


class Task(Model):
    id: Identifier
    name: Name
    duration_min: StrictInt = Field(gt=0, le=1440, multiple_of=15)
    earliest: LocalTime
    preferred: LocalTime
    latest_finish: DayEnd
    priority: StrictInt

    @field_validator("earliest", "preferred", "latest_finish")
    @classmethod
    def validate_grid(cls, value: str) -> str:
        if minutes(value) % 15:
            raise ValueError("Use 15-minute increments.")
        return value

    @model_validator(mode="after")
    def validate_window(self) -> Self:
        if not minutes(self.earliest) <= minutes(self.preferred) < minutes(self.latest_finish):
            raise ValueError("Preferred start must be within the task window.")
        return self


class ReminderSettings(Model):
    enabled: StrictBool
    lead_min: StrictInt

    @field_validator("lead_min")
    @classmethod
    def validate_lead(cls, value: int) -> int:
        if value not in {5, 15, 30}:
            raise ValueError("Choose 5, 15, or 30 minutes.")
        return value


class Household(Model):
    revision: StrictInt = Field(ge=1)
    area: Name
    rate: Number = Field(gt=0)
    days: StrictInt = Field(ge=1, le=31)
    budget: Number = Field(ge=0)
    language: Language
    appliances: list[Appliance]
    tasks: list[Task]
    reminder_settings: ReminderSettings
    presets: list[Preset]
    areas: list[Name]


class HouseholdPatch(Model):
    revision: StrictInt = Field(ge=1)
    area: Name | None = None
    rate: Number | None = Field(default=None, gt=0)
    days: StrictInt | None = Field(default=None, ge=1, le=31)
    budget: Number | None = Field(default=None, ge=0)
    language: Language | None = None
    appliances: list[Appliance] | None = None
    tasks: list[Task] | None = None

    @field_validator("appliances", "tasks")
    @classmethod
    def validate_unique_ids(cls, rows: list[Appliance | Task] | None):
        if rows is not None and len({row.id for row in rows}) != len(rows):
            raise ValueError("Each row must have a unique identifier.")
        return rows

    @model_validator(mode="after")
    def validate_changes(self) -> Self:
        fields = self.model_fields_set - {"revision"}
        if not fields or any(getattr(self, name) is None for name in fields):
            raise ValueError("Supply at least one changed field without null values.")
        return self


class Window(Model):
    start: LocalTime
    end: LocalTime

    @field_validator("end")
    @classmethod
    def validate_end(cls, value: str, info) -> str:
        if info.data.get("start") == value:
            raise ValueError("Start and end must be different.")
        return value


class DemoSchedule(Model):
    area: Name
    windows: list[Window]


class Health(Model):
    status: Literal["ok", "degraded"]
    db_ready: bool
    ai_configured: bool
    vision_configured: bool
    server_time: AwareDatetime


class FieldError(Model):
    path: str
    message: str


class ApiErrorDetail(Model):
    code: str
    message: str
    fields: list[FieldError] = Field(default_factory=list)


class ErrorResponse(Model):
    error: ApiErrorDetail


class EstimateRequest(Model):
    appliances: list[Appliance] | None = None
    days: StrictInt | None = Field(default=None, ge=1, le=31)
    rate: Number | None = Field(default=None, gt=0)

    @field_validator("appliances")
    @classmethod
    def validate_items(cls, rows):
        return HouseholdPatch.validate_unique_ids(rows)


class EstimateItem(Model):
    id: str
    units: Number
    cost: Number


class EstimateAssumptions(Model):
    days: int
    rate: Number
    pricing: Literal["flat_energy_only"]


class Estimate(Model):
    monthly_units: Number
    estimated_cost: Number
    items: list[EstimateItem]
    assumptions: EstimateAssumptions


class Saving(Model):
    id: str
    hours_cut: Number
    units_saved: Number
    money_saved: Number


class SimulateRequest(Model):
    hours_by_id: dict[Identifier, Number]


class Simulation(Model):
    before: Estimate
    after: Estimate
    delta_cost: Number


class BudgetRequest(Model):
    budget: Number = Field(ge=0)


class BudgetChange(Model):
    id: str
    original_hours: Number
    proposed_hours: Number


class BudgetPlan(Model):
    revision: int
    feasible: bool
    original_cost: Number
    proposed_cost: Number
    minimum_cost: Number
    shortfall: Number
    changes: list[BudgetChange]


class OutageWrite(Model):
    revision: StrictInt = Field(ge=1)
    windows: list[Window] = Field(max_length=100)


class OutageSaved(OutageWrite):
    source: Literal["user_entered"]


class DatedSpan(Model):
    start_at: AwareDatetime
    end_at: AwareDatetime


class DatedWindow(Window):
    segments: list[DatedSpan]


class OutageOccurrence(Model):
    start_at: AwareDatetime | None
    end_at: AwareDatetime | None


class OutageDay(Model):
    source: Literal["demo", "user_entered", "missing"]
    windows: list[DatedWindow]
    current: OutageOccurrence | None
    next: OutageOccurrence | None
    date: date


class ReminderSaved(ReminderSettings):
    next_due_at: AwareDatetime | None


class ReminderEvent(Model):
    id: str
    start_at: AwareDatetime
    area: str
    message: str


class Acknowledged(Model):
    status: Literal["acknowledged"]


class Slot(DatedSpan):
    task_id: Identifier


class ScheduleRequest(Model):
    date: date
    extra_windows: list[Window] = Field(default_factory=list, max_length=100)
    previous_slots: list[Slot] = Field(default_factory=list)


class Moved(Model):
    from_slot: Slot = Field(alias="from")
    to: Slot | None
    task_id: str


class Unplaced(Model):
    task_id: str
    reason: str


class ScheduleResult(Model):
    slots: list[Slot]
    moved: list[Moved]
    unplaced: list[Unplaced]
    warnings: list[str]


class ResetRequest(Model):
    confirm: StrictBool

    @field_validator("confirm")
    @classmethod
    def require_confirmation(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Confirm the demo reset first.")
        return value


Period = Annotated[str, StringConstraints(pattern=r"^(?:[1-9][0-9]{3}|0[1-9][0-9]{2}|00[1-9][0-9]|000[1-9])-(?:0[1-9]|1[0-2])$")]
NOTE_CHOICES = ("Energy charge unreadable", "Taxes unreadable", "Adjustment reviewed")


class BillFields(Model):
    period: Period | None
    units: Number | None = Field(ge=0)
    total: Number | None
    energy_charge: Number | None
    taxes: Number | None
    adjustments: Number | None


class BillInput(BillFields):
    period: Period
    units: Number = Field(ge=0)
    total: Number
    energy_charge: Number | None = None
    taxes: Number | None = None
    adjustments: Number | None = None
    notes: Literal["Energy charge unreadable", "Taxes unreadable", "Adjustment reviewed"] | None = None


class Bill(BillInput):
    id: str


class BillMetric(Model):
    field: str
    current: Number | None
    previous: Number | None
    difference: Number | None
    percent_change: Number | None


class BillComparison(Model):
    previous_period: Period
    metrics: list[BillMetric]


class SavedBill(Model):
    bill: Bill
    comparison: BillComparison | None


class BillHistoryRow(Bill):
    comparison: BillComparison | None


class BillAnalysis(Model):
    fields: BillFields
    missing_fields: list[str]
    explanation: str
    mode: Literal["vision", "manual"]


class RecentMessage(Model):
    role: Literal["user", "assistant"]
    content: Annotated[str, StringConstraints(max_length=2000)]


class ChatRequest(Model):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    language: Language
    recent_messages: list[RecentMessage] = Field(default_factory=list, max_length=6)


class BudgetPayload(Model):
    budget: Number
    appliances: list[Appliance]


class BudgetAction(Model):
    type: Literal["apply_budget"]
    payload: BudgetPayload
    revision: int


class ReminderAction(Model):
    type: Literal["set_reminders"]
    payload: ReminderSettings
    revision: int


Action = Annotated[BudgetAction | ReminderAction, Field(discriminator="type")]


class TraceEntry(Model):
    tool: str
    outcome: str


class BudgetCard(Model):
    type: Literal["budget"]
    data: BudgetPlan


class ScheduleCard(Model):
    type: Literal["schedule"]
    data: ScheduleResult


class EstimateCard(Model):
    type: Literal["estimate"]
    data: Estimate


class SavingsCard(Model):
    type: Literal["savings"]
    data: list[Saving]


class SimulationCard(Model):
    type: Literal["simulation"]
    data: Simulation


class OutageCard(Model):
    type: Literal["outage"]
    data: OutageDay


class BillComparisonCard(Model):
    type: Literal["bill_comparison"]
    data: BillComparison


class QuickActionData(Model):
    label: str
    target: str


class QuickAction(Model):
    type: Literal["quick_action"]
    data: QuickActionData


Card = Annotated[
    BudgetCard | ScheduleCard | EstimateCard | SavingsCard | SimulationCard
    | OutageCard | BillComparisonCard | QuickAction, Field(discriminator="type")
]


class ChatResponse(Model):
    answer: str
    mode: Literal["ai", "local"]
    actions: list[Action]
    trace: list[TraceEntry]
    warnings: list[str]
    cards: list[Card]
