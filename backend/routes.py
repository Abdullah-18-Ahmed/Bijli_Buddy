from datetime import date
import json
import re

from fastapi import APIRouter, Body, Header, Request
from python_multipart import MultipartParser
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import parse_options_header
from starlette.concurrency import run_in_threadpool

from agents.graph import run_chat
from agents.provider import ProviderUnavailable
from config import KARACHI
import db
from schemas import (
    Acknowledged, BillAnalysis, BillHistoryRow, BillInput, BudgetPlan, BudgetRequest,
    ChatRequest, ChatResponse, ErrorResponse, Estimate, EstimateRequest, Health, Household, HouseholdPatch,
    Model, OutageDay, OutageSaved, OutageWrite, ReminderEvent, ReminderSaved, ReminderSettings,
    ResetRequest, SavedBill, Saving, ScheduleRequest, ScheduleResult, SimulateRequest, Simulation, Window,
)
from services import bills, budget, energy, household, outages, planner, reminders
from services.household import DomainError

router = APIRouter(prefix="/api", responses={
    403: {"model": ErrorResponse, "description": "Request origin rejected."},
    422: {"model": ErrorResponse, "description": "Invalid input."},
    503: {"model": ErrorResponse, "description": "Local storage unavailable."},
})


def now(request: Request):
    return request.app.state.clock().astimezone(KARACHI)


def snapshot(request: Request) -> Household:
    return household.get_household(request.app.state.settings.database, request.app.state.demo.household.presets)


@router.get("/health", response_model=Health)
def health(request: Request):
    state = request.app.state
    ready = db.check_ready(state.settings.database)
    return {"status": "ok" if ready else "degraded", "db_ready": ready,
            "ai_configured": state.provider.chat_available,
            "vision_configured": state.provider.vision_available, "server_time": now(request)}


@router.get("/household", response_model=Household)
def get_household(request: Request):
    return snapshot(request)


@router.put("/household", response_model=Household)
def put_household(patch: HouseholdPatch, request: Request, x_bijli_action: str | None = Header(default=None)):
    if x_bijli_action not in (None, "budget-apply"):
        raise DomainError(422, "invalid_action", "This action cannot update the household.")
    state = request.app.state
    return household.update_household(state.settings.database, state.demo.household.presets, patch,
                                      now=now(request), budget_apply=x_bijli_action == "budget-apply")


@router.post("/demo/reset", response_model=Household)
def reset_demo(payload: ResetRequest, request: Request):
    return household.restore_demo(request.app.state.settings.database, request.app.state.demo)


@router.get("/outages/{area}", response_model=OutageDay)
def outage_day(area: str, request: Request, date: date | None = None):
    clock = now(request)
    with db.connect(request.app.state.settings.database) as connection:
        source, windows = outages.schedule_for(connection, area)
    return outages.get_day(source, windows, date or clock.date(), clock)


@router.put("/outages/{area}", response_model=OutageSaved)
def save_outages(area: str, payload: OutageWrite, request: Request):
    return outages.save_schedule(request.app.state.settings.database, area, payload.revision,
                                 payload.windows, now(request))


@router.post("/reminders", response_model=ReminderSaved)
def update_reminders(payload: ReminderSettings, request: Request,
                     x_bijli_action: str | None = Header(default=None),
                     if_match: str | None = Header(default=None)):
    revision = None
    if x_bijli_action is not None or if_match is not None:
        if x_bijli_action != "reminder-apply" or not re.fullmatch(r'"[1-9][0-9]*"', if_match or ""):
            raise DomainError(422, "invalid_action", "Review the current reminder proposal before applying it.")
        revision = int(if_match[1:-1])
    return reminders.update_settings(request.app.state.settings.database, payload, now(request), revision)


@router.get("/reminders/due", response_model=list[ReminderEvent])
def due_reminders(request: Request):
    return reminders.list_due(request.app.state.settings.database, now(request))


@router.post("/reminders/{id}/ack", response_model=Acknowledged)
def acknowledge_reminder(id: str, request: Request, payload: Model):
    return reminders.acknowledge(request.app.state.settings.database, id, now(request))


@router.post("/calculate-bill", response_model=Estimate)
def calculate_bill(request: Request, payload: EstimateRequest = Body(default_factory=EstimateRequest)):
    saved = snapshot(request)
    return energy.calculate(saved.appliances if payload.appliances is None else payload.appliances,
                            saved.days if payload.days is None else payload.days,
                            saved.rate if payload.rate is None else payload.rate)


@router.post("/savings", response_model=list[Saving])
def savings(request: Request, payload: Model):
    saved = snapshot(request)
    return energy.rank_savings(saved.appliances, saved.days, saved.rate)


@router.post("/simulate", response_model=Simulation)
def simulate(payload: SimulateRequest, request: Request):
    saved = snapshot(request)
    return energy.simulate(saved.appliances, saved.days, saved.rate, payload.hours_by_id)


@router.post("/budget-plan", response_model=BudgetPlan)
def budget_plan(payload: BudgetRequest, request: Request):
    return budget.build_budget_plan(snapshot(request), payload.budget)


@router.post("/smart-schedule", response_model=ScheduleResult)
def smart_schedule(payload: ScheduleRequest, request: Request):
    state = request.app.state
    with db.connect(state.settings.database) as connection:
        saved = db.read_household(connection, state.demo.household.presets)
        source, windows = outages.schedule_for(connection, saved.area)
    return planner.plan_day(saved.tasks, payload.date, source, windows, now(request),
                            payload.extra_windows, payload.previous_slots)


@router.post("/bills", response_model=SavedBill)
def save_bill(payload: BillInput, request: Request, idempotency_key: str | None = Header(default=None)):
    return bills.save_confirmed(request.app.state.settings.database, payload, idempotency_key)


@router.get("/bills", response_model=list[BillHistoryRow])
def list_bills(request: Request):
    return bills.list_confirmed(request.app.state.settings.database)


async def read_upload(request: Request) -> bytes:
    media, parameters = parse_options_header(request.headers.get("content-type", ""))
    boundary = parameters.get(b"boundary")
    if media != b"multipart/form-data":
        raise DomainError(415, "unsupported_media", "Send the photo and confirmation as multipart form data.")
    if not boundary or len(boundary) > 70:
        raise DomainError(422, "invalid_upload", "The photo upload is incomplete.")
    limit = bills.MAX_IMAGE_BYTES + 65536
    pieces: dict[bytes, bytearray] = {}
    headers: dict[bytes, bytes] = {}
    field, value = bytearray(), bytearray()
    current = None
    ended = False
    header_bytes = 0

    def invalid():
        return DomainError(422, "invalid_upload", "Supply one photo and explicit consent.")

    def part_begin():
        nonlocal current, header_bytes
        current, header_bytes = None, 0
        headers.clear()

    def append_header(target, data, start, end):
        nonlocal header_bytes
        header_bytes += end - start
        if header_bytes > 8192:
            raise invalid()
        target.extend(data[start:end])

    def header_end():
        key = bytes(field).lower()
        if key in headers:
            raise invalid()
        headers[key] = bytes(value)
        field.clear()
        value.clear()

    def headers_finished():
        nonlocal current
        disposition, options = parse_options_header(headers.get(b"content-disposition", b""))
        current = options.get(b"name")
        if disposition != b"form-data" or current not in {b"file", b"consent"} or current in pieces:
            raise invalid()
        pieces[current] = bytearray()

    def part_data(data, start, end):
        target = pieces[current]
        maximum = bills.MAX_IMAGE_BYTES if current == b"file" else 16
        if len(target) + end - start > maximum:
            if current != b"file":
                raise invalid()
            raise DomainError(413, "image_too_large", "Choose a photo no larger than 5 MiB.")
        target.extend(data[start:end])

    def complete():
        nonlocal ended
        ended = True

    parser = MultipartParser(boundary, {
        "on_part_begin": part_begin,
        "on_header_field": lambda data, start, end: append_header(field, data, start, end),
        "on_header_value": lambda data, start, end: append_header(value, data, start, end),
        "on_header_end": header_end,
        "on_headers_finished": headers_finished,
        "on_part_data": part_data,
        "on_end": complete,
    })
    received = 0
    try:
        async for chunk in request.stream():
            received += len(chunk)
            if received > limit:
                raise DomainError(413, "image_too_large", "Choose a photo no larger than 5 MiB.")
            if chunk:
                parser.write(chunk)
        parser.finalize()
    except MultipartParseError as error:
        raise invalid() from error
    if not ended or not pieces.get(b"file") or pieces.get(b"consent", b"").strip() != b"true":
        raise invalid()
    return bytes(pieces[b"file"])


@router.post("/analyze-bill", response_model=BillAnalysis, openapi_extra={"requestBody": {
    "required": True, "content": {"multipart/form-data": {"schema": {"type": "object",
        "required": ["file", "consent"], "properties": {"file": {"type": "string", "format": "binary"},
        "consent": {"type": "boolean"}}}}}
}})
async def analyze_bill(request: Request):
    state = request.app.state
    async with state.image_gate:
        raw = await read_upload(request)
        sanitized, first_frame = await run_in_threadpool(bills.prepare_image, raw)
        del raw
        try:
            extracted = await state.provider.extract_bill(sanitized)
        except (ProviderUnavailable, TimeoutError):
            extracted = None
        return bills.extraction_result(extracted, first_frame)


def chat_snapshot(request: Request):
    state = request.app.state
    with db.connect(state.settings.database) as connection:
        current = db.read_household(connection, state.demo.household.presets)
        schedules = {
            row["area"]: (
                row["source"] or "missing",
                outages.normalize([Window.model_validate(item) for item in json.loads(row["windows_json"] or "[]")]),
            ) for row in db.area_schedules(connection)
        }
        history = bills.read_confirmed(connection)
    return current, schedules, history


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, request: Request):
    current, schedules, history = await run_in_threadpool(chat_snapshot, request)
    return await run_chat(request.app.state.graph, {
        **payload.model_dump(), "now": now(request), "household": current,
        "schedules": schedules, "bills": history, "recent_messages": payload.recent_messages,
    })
