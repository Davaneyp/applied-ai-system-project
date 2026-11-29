"""Guardrails: checks that run before and after the AI so the scheduler only sees safe, valid data.

Three checkpoints, matching diagrams/architecture.mmd:

1. check_request(text)        - before the LLM: empty, too long, or a pet emergency.
2. build_owner(parsed)        - after the LLM: turns its JSON into Owner/Pet/Task objects,
                                fixing or dropping bad values and recording each issue.
3. check_plan(scheduler)      - after scheduling: warns about skipped medication or
                                high-priority care and time conflicts.
   check_explanation(text)    - on AI-written text: blocks dosing advice.

None of these call the LLM, so they are fast, free, and fully unit-tested.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from pawpal_system import FREQUENCIES, PRIORITY_VALUES, Owner, Pet, Scheduler, Task

MAX_REQUEST_CHARS = 2000
MAX_DAY_MINUTES = 24 * 60
MAX_TASK_MINUTES = 8 * 60
MAX_PET_AGE = 40
SPECIES = ("dog", "cat", "other")

VET_MESSAGE = (
    "This sounds like it could be an emergency. PawPal AI can't help with that. "
    "Please contact your veterinarian or an emergency animal hospital right away."
)

# Phrases that mean the owner needs a vet now, not a care schedule.
EMERGENCY_PATTERNS = [
    r"\bnot breathing\b",
    r"\b(can'?t|cannot|trouble|difficulty) breath(e|ing)\b",
    r"\bseizur(e|es|ing)\b",
    r"\bpoison(ed|ing)?\b",
    r"\b(ate|eaten|swallowed|ingested)\b.*\b(chocolate|grapes?|raisins?|xylitol|antifreeze|rat poison|medication|pills?)\b",
    r"\bhit by a car\b",
    r"\bbleeding (heavily|a lot|badly|won'?t stop)\b",
    r"\bunconscious\b|\bcollapsed?\b|\bunresponsive\b",
    r"\bbloat(ed|ing)?\b",
]

# Dosing advice in AI-written text: an amount with a measured dose unit ("5 mg", "2.5ml").
# Counts like "1 pill" are left alone, since owners write those in their own tasks.
DOSING_PATTERN = re.compile(r"\b\d+(\.\d+)?\s?(mg|milligrams?|ml|milliliters?|cc|mg/kg)\b", re.I)


@dataclass
class CheckResult:
    """The outcome of a guardrail check: ok, plus a message for the user when it isn't."""

    ok: bool
    message: str = ""


@dataclass
class BuildResult:
    """The owner built from the AI's output, plus every issue found along the way."""

    owner: Owner | None
    issues: list[str] = field(default_factory=list)
    needs_clarification: bool = False


# 1. Before the LLM ---------------------------------------------------------------


def check_request(text: str) -> CheckResult:
    """Reject empty, overly long, or emergency requests before spending an API call."""
    stripped = (text or "").strip()
    if not stripped:
        return CheckResult(False, "Please describe your pets and how much time you have today.")
    if len(stripped) > MAX_REQUEST_CHARS:
        return CheckResult(
            False,
            f"That request is {len(stripped)} characters. Please keep it under {MAX_REQUEST_CHARS}.",
        )
    lowered = stripped.lower()
    if any(re.search(pattern, lowered) for pattern in EMERGENCY_PATTERNS):
        return CheckResult(False, VET_MESSAGE)
    return CheckResult(True)


# 2. After the LLM ----------------------------------------------------------------


def build_owner(parsed, owner_name: str = "you") -> BuildResult:
    """Turn the parser's output into a valid Owner, or explain why it can't.

    `parsed` is an ai_parser.ParsedRequest (duck-typed so this module never imports
    the API client). Bad values are fixed when the intent is clear (e.g. "High" ->
    "high") and dropped with an issue otherwise, so one bad task never sinks the plan.
    """
    if not parsed.is_pet_care_request:
        return BuildResult(
            None,
            ["That doesn't look like a pet care request. Try describing your pets and your day."],
            needs_clarification=True,
        )

    issues: list[str] = []
    if parsed.clarification_question:
        issues.append(parsed.clarification_question)

    minutes = parsed.available_minutes
    if minutes is None:
        # Claude usually asks for the time budget itself; only add our question if it didn't.
        if not any("time" in issue.lower() for issue in issues):
            issues.append("How much time do you have for pet care today?")
        return BuildResult(None, issues, needs_clarification=True)
    if not 1 <= minutes <= MAX_DAY_MINUTES:
        return BuildResult(
            None,
            issues + [f"Available time must be between 1 and {MAX_DAY_MINUTES} minutes (got {minutes})."],
            needs_clarification=True,
        )

    owner = Owner(name=owner_name, available_minutes=minutes)
    seen_names: set[str] = set()
    for parsed_pet in parsed.pets:
        pet = _build_pet(parsed_pet, seen_names, issues)
        if pet is None:
            continue
        for parsed_task in parsed_pet.tasks:
            task = _build_task(parsed_task, pet.name, issues)
            if task is not None:
                pet.add_task(task)
        owner.add_pet(pet)

    if not owner.get_all_tasks():
        return BuildResult(
            None,
            issues + ["I couldn't find any care tasks. What does each pet need today?"],
            needs_clarification=True,
        )
    return BuildResult(owner, issues)


def _build_pet(parsed_pet, seen_names: set[str], issues: list[str]) -> Pet | None:
    """Make a Pet, normalizing species and age; skip pets with no name or a duplicate name."""
    name = (parsed_pet.name or "").strip()
    if not name:
        issues.append("Skipped a pet with no name.")
        return None
    if name.lower() in seen_names:
        issues.append(f"'{name}' was listed twice; merged into one pet.")
        return None
    seen_names.add(name.lower())

    species = (parsed_pet.species or "").strip().lower()
    if species not in SPECIES:
        species = "other"

    age = parsed_pet.age if parsed_pet.age is not None else 0
    if not 0 <= age <= MAX_PET_AGE:
        issues.append(f"Ignored an unlikely age ({age}) for {name}.")
        age = 0

    return Pet(name=name, species=species, age=age, special_needs=list(parsed_pet.special_needs))


def _build_task(parsed_task, pet_name: str, issues: list[str]) -> Task | None:
    """Make a Task, fixing small formatting problems; drop it with an issue if it's invalid."""
    description = (parsed_task.description or "").strip()
    if not description:
        issues.append(f"Skipped a task with no description for {pet_name}.")
        return None

    duration = parsed_task.duration_minutes
    if not 1 <= duration <= MAX_TASK_MINUTES:
        issues.append(
            f"Skipped '{description}' for {pet_name}: {duration} minutes is outside 1-{MAX_TASK_MINUTES}."
        )
        return None

    priority = (parsed_task.priority or "medium").strip().lower()
    if priority not in PRIORITY_VALUES:
        priority = "medium"
    frequency = (parsed_task.frequency or "daily").strip().lower()
    if frequency not in FREQUENCIES:
        frequency = "daily"
    time = _normalize_time(parsed_task.time)
    if parsed_task.time and time is None:
        issues.append(f"Ignored the time '{parsed_task.time}' for '{description}'; it will be scheduled flexibly.")

    try:
        return Task(
            description=description,
            duration_minutes=duration,
            priority=priority,
            frequency=frequency,
            category=(parsed_task.category or "general").strip().lower(),
            time=time,
        )
    except ValueError as error:  # Task's own validation is the last line of defense.
        issues.append(f"Skipped '{description}' for {pet_name}: {error}.")
        return None


def _normalize_time(value: str | None) -> str | None:
    """Return a zero-padded "HH:MM" for inputs like "8:05" or "08:05", else None."""
    if not value:
        return None
    match = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*", value)
    if not match:
        return None
    hours, minutes = int(match.group(1)), int(match.group(2))
    if hours > 23 or minutes > 59:
        return None
    return f"{hours:02d}:{minutes:02d}"


# 3. After scheduling -------------------------------------------------------------


def check_plan(scheduler: Scheduler) -> list[str]:
    """Return safety warnings for a generated plan (call after generate_plan())."""
    warnings = []
    for task in scheduler.skipped:
        pet = scheduler.pet_name_for(task)
        if task.category in ("meds", "medication", "medicine"):
            warnings.append(
                f"Medication '{task.description}' for {pet} didn't fit in your time. "
                "Don't skip medication: make time for it or ask your vet."
            )
        elif task.priority == "high":
            warnings.append(f"High-priority task '{task.description}' for {pet} didn't fit in your time.")
    warnings.extend(scheduler.conflicts)
    return warnings


def check_explanation(text: str) -> CheckResult:
    """Block AI-written text that gives medication doses; PawPal AI never gives dosing advice."""
    if DOSING_PATTERN.search(text or ""):
        return CheckResult(
            False,
            "The explanation was withheld because it mentioned medication doses. "
            "Always follow your veterinarian's dosing instructions.",
        )
    return CheckResult(True)
