"""Plan explainer: Claude explains a finished plan using retrieved knowledge base documents.

The retrieved documents are passed with citations enabled, so every care tip in the
explanation is tied to the document it came from. The scheduler has already decided the
plan; Claude only explains it and points out anything the documents suggest adjusting.
The text then goes through guardrails.check_explanation() before anyone sees it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ai_parser import EFFORT, FALLBACK_BETA, MODEL, AIError, call_claude, get_client
from guardrails import check_explanation
from pawpal_system import Scheduler
from retriever import Document

SYSTEM_PROMPT = """\
You explain a pet owner's daily care plan to them. A scheduler already made the plan from
the owner's priorities and time budget. Do not change the plan or add tasks.

Write at most 120 words in plain, friendly language, with no headings:
1. One or two sentences on why the plan looks the way it does (what came first, and what
   was skipped for lack of time, if anything).
2. One to three practical tips from the provided documents that matter for these specific
   pets and this plan. If a document suggests a change to the plan's timing or contents
   (for example, the order of exercise and meals), say so as a suggestion.

Only give care advice that the documents support, and cite them. If the documents don't
cover something, don't add advice about it. Never give medication doses, diagnose, or tell
the owner to change medication; say to follow their vet's instructions instead.
"""


@dataclass
class Explanation:
    """Claude's explanation of a plan, with numbered sources matching the [n] markers."""

    text: str
    sources: list[Document] = field(default_factory=list)
    blocked: bool = False


def describe_plan(scheduler: Scheduler, warnings: list[str]) -> str:
    """Summarize the pets and the finished plan as text for Claude."""
    lines = ["Pets:"]
    for pet in scheduler.owner.pets:
        details = [pet.species]
        if pet.age:
            details.append(f"{pet.age} years old")
        if pet.special_needs:
            details.append("special needs: " + ", ".join(pet.special_needs))
        lines.append(f"- {pet.name} ({'; '.join(details)})")
    lines += ["", scheduler.explain_plan()]
    if warnings:
        lines += ["", "Warnings already shown to the owner:"] + [f"- {w}" for w in warnings]
    return "\n".join(lines)


def explain_plan(
    scheduler: Scheduler, documents: list[Document], warnings: list[str] | None = None, client=None
) -> Explanation:
    """Ask Claude to explain the plan with cited tips. Raises AIError if the call fails."""
    client = client or get_client()
    content = [
        {
            "type": "document",
            "source": {"type": "text", "media_type": "text/plain", "data": doc.text},
            "title": doc.title,
            "citations": {"enabled": True},
        }
        for doc in documents
    ]
    content.append({"type": "text", "text": describe_plan(scheduler, warnings or [])})

    response = call_claude(
        client.beta.messages.create,
        model=MODEL,
        max_tokens=16000,
        betas=[FALLBACK_BETA],
        fallbacks="default",
        output_config={"effort": EFFORT},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content}],
    )
    if response.stop_reason == "refusal":
        raise AIError("Claude couldn't explain this plan.")

    text, cited = _with_citation_markers(response.content)
    sources = [documents[i] for i in cited]

    check = check_explanation(text)
    if not check.ok:
        return Explanation(check.message, [], blocked=True)
    return Explanation(text.strip(), sources)


def _with_citation_markers(blocks) -> tuple[str, list[int]]:
    """Join Claude's text blocks, adding [n] after cited passages.

    Returns the text and the document indexes in the order they were first cited, so
    [1] is the first document cited, [2] the second, and so on.
    """
    order: list[int] = []
    parts = []
    for block in blocks:
        if block.type != "text":
            continue  # thinking blocks and fallback markers aren't part of the answer
        parts.append(block.text)
        markers = []
        for citation in getattr(block, "citations", None) or []:
            index = citation.document_index
            if index not in order:
                order.append(index)
            marker = f"[{order.index(index) + 1}]"
            if marker not in markers:
                markers.append(marker)
        parts.extend(markers)
    return "".join(parts), order
