"""The full PawPal AI pipeline, shared by main.py, app.py, and evaluate.py.

check_request -> parse_request (Claude) -> build_owner -> Scheduler -> check_plan
-> retriever.search -> explain_plan (Claude, with citations) -> check_explanation
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from ai_parser import AIError, ParsedRequest, get_client, parse_request
from explainer import Explanation, explain_plan
from guardrails import VET_MESSAGE, build_owner, check_plan, check_request
from pawpal_system import Scheduler
from retriever import Document, search


@dataclass
class PipelineResult:
    """Everything one request produced. `status` says which branch the request took.

    status is one of:
      "emergency" - check_request found an emergency; message says to contact a vet
      "invalid"   - check_request rejected the text (empty or too long)
      "error"     - a Claude call failed; message explains why
      "clarify"   - the request couldn't become a plan; questions says what's missing
      "plan"      - a plan was made
    """

    status: str
    message: str = ""
    questions: list[str] = field(default_factory=list)
    parsed: ParsedRequest | None = None
    scheduler: Scheduler | None = None
    notes: list[str] = field(default_factory=list)  # fixes build_owner made
    warnings: list[str] = field(default_factory=list)  # from check_plan
    documents: list[Document] = field(default_factory=list)
    explanation: Explanation | None = None
    explanation_error: str = ""


def run_pipeline(
    text: str,
    day_start: str = "08:00",
    explain: bool = True,
    use_examples: bool = True,
    client=None,
    plan_date: date | None = None,
) -> PipelineResult:
    """Run one request through every step, stopping at the first guardrail that blocks it."""
    request_check = check_request(text)
    if not request_check.ok:
        status = "emergency" if request_check.message == VET_MESSAGE else "invalid"
        return PipelineResult(status, request_check.message)

    try:
        client = client or get_client()
        parsed = parse_request(text, client=client, use_examples=use_examples)
    except AIError as error:
        return PipelineResult("error", str(error))

    built = build_owner(parsed)
    if built.needs_clarification:
        return PipelineResult("clarify", questions=built.issues, parsed=parsed)

    scheduler = Scheduler(built.owner, day_start=day_start, plan_date=plan_date)
    scheduler.generate_plan()
    result = PipelineResult(
        "plan", parsed=parsed, scheduler=scheduler, notes=built.issues, warnings=check_plan(scheduler)
    )

    if explain:
        result.documents = search(built.owner)
        try:
            result.explanation = explain_plan(scheduler, result.documents, result.warnings, client=client)
        except AIError as error:
            # The plan is still useful without an explanation, so report this softly.
            result.explanation_error = str(error)
    return result
