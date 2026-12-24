from unicodedata import category

import db
from schemas import Household, HouseholdPatch, Preset


class DomainError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def validate_area(name: str) -> str:
    identifier = db.area_key(name)
    if not identifier or any(character in "/\\" or category(character).startswith("C") for character in identifier):
        raise DomainError(422, "validation_error", "Enter an area name without path separators or control characters.")
    return identifier


def get_household(path: db.Database, presets: list[Preset]) -> Household:
    with db.connect(path) as connection:
        return db.read_household(connection, presets)


def require_revision(current: int, submitted: int) -> None:
    if current != submitted:
        raise DomainError(409, "stale_revision", "Household settings changed. Refresh and review your edits.")


def update_household(path: db.Database, presets: list[Preset], patch: HouseholdPatch,
                     *, now=None, budget_apply: bool = False) -> Household:
    with db.connect(path, write=True) as connection:
        current = db.read_household(connection, presets)
        require_revision(current.revision, patch.revision)
        if budget_apply:
            from services.budget import build_budget_plan, proposed_appliances

            if patch.model_fields_set != {"revision", "budget", "appliances"}:
                raise DomainError(422, "invalid_budget_action", "Review the complete budget proposal before applying it.")
            proposal = build_budget_plan(current, patch.budget)
            if {row.id: row for row in proposed_appliances(current, proposal)} != {
                row.id: row for row in patch.appliances
            }:
                raise DomainError(409, "mismatched_budget_action", "The reviewed proposal no longer matches. Generate it again.")
        changes = {key for key in patch.model_fields_set - {"revision"}
                   if getattr(patch, key) != getattr(current, key)}
        if not changes:
            return current
        area = current.area
        if "area" in changes:
            validate_area(patch.area)
            area_id = db.save_area(connection, patch.area)
            area = connection.execute("SELECT name FROM areas WHERE id=?", (area_id,)).fetchone()["name"]
            if area == current.area:
                changes.remove("area")
        if not changes:
            return current
        if "appliances" in changes:
            db.replace_appliances(connection, patch.appliances)
        if "tasks" in changes:
            db.replace_tasks(connection, patch.tasks)
        connection.execute(
            "UPDATE household SET area_id=?,rate=?,days=?,budget=?,language=?,revision=revision+1 WHERE id=1",
            (
                db.area_key(area), str(patch.rate if "rate" in changes else current.rate),
                patch.days if "days" in changes else current.days,
                str(patch.budget if "budget" in changes else current.budget),
                patch.language if "language" in changes else current.language,
            ),
        )
        if "area" in changes and now is not None:
            from services.reminders import reconcile

            reconcile(connection, now)
        return db.read_household(connection, presets)


def restore_demo(path: db.Database, demo: db.Demo) -> Household:
    with db.connect(path, write=True) as connection:
        db.seed_household(connection, demo, restore=True)
        return db.read_household(connection, demo.household.presets)
