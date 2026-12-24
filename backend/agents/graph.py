from datetime import timedelta
from decimal import Decimal
import re
import unicodedata

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from agents.provider import ProviderUnavailable
from agents.state import GraphState, Intent, IntentBatch
from agents.tools import build_tools
from services.budget import proposed_appliances
from services.household import DomainError

ROLES = {
    "outage_role": {"outage": "lookup_outages", "reminder": "propose_reminders"},
    "bill_role": {"estimate": "estimate_energy", "compare": "compare_bills"},
    "savings_role": {"savings": "rank_savings", "simulation": "simulate_usage", "budget": "plan_budget"},
    "planning_role": {"planning": "plan_tasks"},
}
CARD_TYPES = {"planning": "schedule", "compare": "bill_comparison"}
TEXT = {
    "en": {
        "budget": "The proposed monthly cost is Rs. {amount}.",
        "slot": "{task} can run from {start} to {end} on {date}.",
        "estimate": "Estimated monthly energy cost is Rs. {amount}.",
        "outage": "The outage card shows the supplied schedule and its source.",
        "savings": "Review the ranked reductions and estimated savings.",
        "simulation": "Review the before and after estimates in the preview.",
        "compare": "The card compares two confirmed billing periods.",
        "reminder": "Review the reminder settings before applying them.",
        "unknown": "Choose a quick action or ask about a budget, bill, outage, savings, or task.",
        "budget_missing": "What monthly budget should I use?",
        "missing_bill": "Save an earlier confirmed bill to compare billing periods.",
        "no_slot": "No suitable placement was found. Review the planning card.",
        "provider": "AI assistance is unavailable. Local assistance is active.",
        "checked": "Completed the requested check.",
        "failed": "The check needs corrected or additional input.",
        "infeasible": "The proposed cost is still above the target. Review the shortfall.",
        "checked_estimate": "Calculated usage for {count} appliances.",
        "checked_savings": "Found {count} savings recommendations.",
        "checked_outage": "Checked {count} supplied outage windows.",
        "checked_schedule": "Placed {count} household tasks.",
        "checked_budget": "Reviewed {count} proposed usage changes.",
    },
    "roman_ur": {
        "budget": "Andazay ke mutabiq kharcha Rs. {amount} hai.",
        "slot": "{date} ko {task} {start} se {end} tak kar sakte hain.",
        "estimate": "Mahinay ka andaza Rs. {amount} hai.",
        "outage": "Outage card mein schedule aur us ka source dekhein.",
        "savings": "Bachat ke options aur un ke andazay dekhein.",
        "simulation": "Preview mein pehle aur baad ka andaza dekhein.",
        "compare": "Bill card mein do tasdeeq shuda bill dekhein.",
        "reminder": "Reminder ki settings dekh kar tasdeeq karein.",
        "unknown": "Budget, bill, outage, bachat ya ghar ke kaam ke baare mein poochhein.",
        "budget_missing": "Mahinay ka budget kitna hai?",
        "missing_bill": "Muqable ke liye pehle ka tasdeeq shuda bill save karein.",
        "no_slot": "Munasib waqt nahi mila. Plan dekhein.",
        "provider": "AI dastiyab nahi hai. Local madad jari hai.",
        "checked": "Darkhwast ki jaanch mukammal hui.",
        "failed": "Is jaanch ke liye durust ya mazeed maloomat chahiye.",
        "infeasible": "Yeh budget poora nahi hota. Baqi farq dekhein.",
        "checked_estimate": "{count} appliances ka kharcha nikala.",
        "checked_savings": "{count} bachat ke options milay.",
        "checked_outage": "{count} outage windows dekhi.",
        "checked_schedule": "{count} kaamon ke liye waqt mila.",
        "checked_budget": "{count} tabdeeliyon ka andaza lagaya.",
    },
    "ur": {
        "budget": "تجویز کے مطابق ماہانہ تخمینہ Rs. {amount} ہے۔",
        "slot": "{date} کو {task} کے لیے {start} سے {end} تک وقت دستیاب ہے۔",
        "estimate": "بجلی کی ماہانہ لاگت کا تخمینہ Rs. {amount} ہے۔",
        "outage": "بجلی کی بندش کا شیڈول اور اس کا ذریعہ کارڈ میں دیکھیں۔",
        "savings": "بچت کی تجاویز اور تخمینے دیکھیں۔",
        "simulation": "عارضی تخمینے میں پہلے اور بعد کی لاگت دیکھیں۔",
        "compare": "کارڈ میں تصدیق شدہ بلوں کا موازنہ دیکھیں۔",
        "reminder": "محفوظ کرنے سے پہلے یاددہانی کی ترتیبات دیکھیں۔",
        "unknown": "بجٹ، بل، بندش، بچت یا گھریلو کام کے بارے میں پوچھیں۔",
        "budget_missing": "ماہانہ بجٹ کتنا ہے؟",
        "missing_bill": "موازنے کے لیے پچھلا تصدیق شدہ بل محفوظ کریں۔",
        "no_slot": "موزوں وقت نہیں ملا۔ منصوبہ دیکھیں۔",
        "provider": "اے آئی دستیاب نہیں۔ مقامی مدد جاری ہے۔",
        "checked": "درخواست کی جانچ مکمل ہوئی۔",
        "failed": "اس جانچ کے لیے مزید یا درست معلومات درکار ہیں۔",
        "infeasible": "یہ بجٹ پورا نہیں ہوتا۔ باقی فرق دیکھیں۔",
        "checked_estimate": "{count} آلات کی لاگت کا حساب کیا۔",
        "checked_savings": "بچت کی {count} تجاویز ملیں۔",
        "checked_outage": "بندش کے {count} اوقات دیکھے۔",
        "checked_schedule": "{count} گھریلو کاموں کے اوقات مقرر کیے۔",
        "checked_budget": "{count} مجوزہ تبدیلیوں کا جائزہ لیا۔",
    },
}

QUICK = {
    "en": ("Outages", "Savings", "Daily plan", "Bill review"),
    "roman_ur": ("Bijli ki bandish", "Bachat", "Aaj ka plan", "Bill dekhein"),
    "ur": ("بجلی کی بندش", "بچت", "روزانہ منصوبہ", "بل دیکھیں"),
}
TARGETS = ("#outages", "#savings", "#daily-plan", "#bill-review")


def local_intents(message, now, household=None) -> list[Intent]:
    text = " ".join(unicodedata.normalize("NFKC", message).casefold().split())
    tomorrow = bool(re.search(r"\b(?:tomorrow|kal)\b|کل", text))
    day = now.date() + timedelta(days=int(tomorrow))
    found = []
    if re.search(r"\bbudget\b|بجٹ", text):
        target = re.search(r"(?:\bbudget\b|بجٹ)\s*(?:(?:is|hai|rs\.?|pkr)\s*)*([0-9][0-9,]*(?:\.[0-9]+)?)", text)
        amount = Decimal(target.group(1).replace(",", "")) if target else None
        found.append(Intent(kind="budget", budget=amount))
    if re.search(r"\b(?:laundry|kapray|kapre)\b|کپڑے", text):
        found.append(Intent(kind="planning", date=day))
    if re.search(r"\b(?:reminder|remind|yaad dilao|notification)\b|یاددہانی", text):
        lead = re.search(r"\b(5|15|30)\b", text)
        found.append(Intent(kind="reminder", enabled=not bool(re.search(r"\b(?:off|disable|band)\b", text)),
                            lead_min=int(lead.group(1)) if lead else None))
    if re.search(r"\b(?:outage|load[- ]?shedding|bijli kab|power cut)\b|بندش", text):
        area = next((name for name in household.areas if name.casefold() in text), None) if household else None
        found.append(Intent(kind="outage", date=day, area=area))
    if re.search(r"\b(?:savings?|bachat)\b|بچت", text):
        found.append(Intent(kind="savings"))
    if re.search(r"\bbills?\b|بل", text):
        found.append(Intent(kind="compare" if re.search(r"compar|history|pichl|موازنہ", text) else "estimate"))
    return found


def tool_parameters(intent: Intent, state: GraphState) -> dict | None:
    match intent.kind:
        case "budget":
            return {"budget": intent.budget} if intent.budget is not None else None
        case "planning":
            return {"date": intent.date or state["now"].date(), "extra_windows": intent.extra_windows or [],
                    "task_id": intent.task_id}
        case "outage":
            return {"area": intent.area, "date": intent.date}
        case "reminder":
            return {"enabled": intent.enabled if intent.enabled is not None else True,
                    "lead_min": intent.lead_min or state["household"].reminder_settings.lead_min}
        case "simulation":
            return {"hours_by_id": intent.hours_by_id} if intent.hours_by_id else None
        case "compare":
            return {"period": intent.period}
        case "estimate":
            return {"appliances": intent.appliances, "days": intent.days, "rate": intent.rate}
        case _:
            return {}


def execute_role(role: str, state: GraphState) -> dict:
    tools = build_tools(state)
    cards, actions, trace, warnings = (list(state[name]) for name in ("cards", "actions", "trace", "warnings"))
    labels = TEXT[state["language"]]
    household = state["household"]
    for intent in state["intents"]:
        tool = ROLES[role].get(intent.kind)
        if tool is None:
            continue
        params = tool_parameters(intent, state)
        if params is None:
            warnings.append(labels["budget_missing"] if intent.kind == "budget" else labels["failed"])
            continue
        try:
            result = tools[tool].invoke(params)
        except (DomainError, ValidationError):
            trace.append({"tool": tool, "outcome": labels["failed"]})
            warnings.append(labels["failed"])
            continue
        outcome = labels["checked"]
        if intent.kind == "savings":
            outcome = labels["checked_savings"].format(count=len(result))
        else:
            counted = {"estimate": ("checked_estimate", "items"), "outage": ("checked_outage", "windows"),
                       "planning": ("checked_schedule", "slots"), "budget": ("checked_budget", "changes")}
            if intent.kind in counted:
                label, key = counted[intent.kind]
                outcome = labels[label].format(count=len(result[key]))
            elif intent.kind == "compare" and result is None:
                outcome = labels["missing_bill"]
        trace.append({"tool": tool, "outcome": outcome})
        if intent.kind == "reminder":
            actions.append({"type": "set_reminders",
                            "payload": {name: result[name] for name in ("enabled", "lead_min")},
                            "revision": household.revision})
        elif intent.kind == "compare" and result is None:
            warnings.append(labels["missing_bill"])
        else:
            cards.append({"type": CARD_TYPES.get(intent.kind, intent.kind), "data": result})
            if intent.kind == "budget":
                actions.append({"type": "apply_budget", "revision": household.revision,
                                "payload": {"budget": intent.budget, "appliances": proposed_appliances(household, result)}})
    return {"cards": cards, "actions": actions, "trace": trace, "warnings": warnings,
            "pending": state["pending"][1:]}


def render(state: GraphState) -> dict:
    labels = TEXT[state["language"]]
    lines = []
    for card in state["cards"]:
        kind, data = card["type"], card["data"]
        if kind == "budget":
            lines.append(labels["budget"].format(amount=f"{data['proposed_cost']:,.2f}"))
            if not data["feasible"]:
                lines.append(labels["infeasible"])
        elif kind == "estimate":
            lines.append(labels["estimate"].format(amount=f"{data['estimated_cost']:,.2f}"))
        elif kind == "schedule":
            if data["slots"]:
                task_names = {row.id: row.name for row in state["household"].tasks}
                for slot in data["slots"]:
                    lines.append(labels["slot"].format(task=task_names[slot.task_id],
                                 start=f"{slot.start_at:%H:%M}", end=f"{slot.end_at:%H:%M}",
                                 date=f"{slot.start_at:%Y-%m-%d}"))
            else:
                lines.append(labels["no_slot"])
        else:
            lines.append(labels["compare" if kind == "bill_comparison" else kind])
    if any(action["type"] == "set_reminders" for action in state["actions"]):
        lines.append(labels["reminder"])
    if not lines and not state["actions"]:
        cards = [{"type": "quick_action", "data": {"label": label, "target": target}}
                 for label, target in zip(QUICK[state["language"]], TARGETS, strict=True)]
        answer = " ".join(state["warnings"]) or labels["unknown"]
        return {"answer": answer, "cards": cards}
    return {"answer": " ".join(lines)}


def compile_graph(provider):
    async def supervisor(state):
        household = state["household"]
        intents = local_intents(state["message"], state["now"], household)
        mode, alerts = "local", []
        if not intents and provider.chat_available:
            try:
                response = await provider.classify(state["message"], {
                    "area": household.area, "revision": household.revision,
                    "now": state["now"].isoformat(), "language": state["language"],
                    "tasks": [(row.id, row.name) for row in household.tasks],
                    "appliances": [(row.id, row.name) for row in household.appliances],
                    "recent": [message.model_dump() for message in state.get("recent_messages", [])],
                })
                intents = IntentBatch.model_validate(response).intents
                mode = "ai"
            except (ProviderUnavailable, TimeoutError, ValidationError):
                alerts.append(TEXT[state["language"]]["provider"])
        unique = {}
        for intent in intents:
            unique.setdefault(intent.kind, intent)
        pending = [role for role, supported in ROLES.items() if supported.keys() & unique.keys()]
        return {"intents": list(unique.values()), "pending": pending, "mode": mode,
                "cards": [], "actions": [], "trace": [], "warnings": alerts}

    def dispatch(state):
        return state["pending"][0] if state["pending"] else "render"

    graph = StateGraph(GraphState)
    graph.add_node("supervisor", supervisor)
    graph.add_node("render", render)
    for role in ROLES:
        graph.add_node(role, lambda state, selected=role: execute_role(selected, state))
        graph.add_conditional_edges(role, dispatch, [*ROLES, "render"])
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", dispatch, [*ROLES, "render"])
    graph.add_edge("render", END)
    return graph.compile()


async def run_chat(graph, state):
    try:
        result = await graph.ainvoke(state, config={"recursion_limit": 20})
    except GraphRecursionError:
        return {"answer": TEXT[state["language"]]["unknown"], "mode": "local",
                "cards": [], "actions": [], "trace": [], "warnings": []}
    return {key: result[key] for key in ("answer", "mode", "cards", "actions", "trace", "warnings")}
