"""Tests for the explainer and the full pipeline, using a fake Claude client (no API calls)."""

from datetime import date
from types import SimpleNamespace

from ai_parser import ParsedPet, ParsedRequest, ParsedTask
from explainer import explain_plan
from pipeline import run_pipeline

TODAY = date.today()  # build_owner gives tasks today's due date, so the plan date must match


def text_block(text, cited_docs=()):
    citations = [SimpleNamespace(document_index=i) for i in cited_docs]
    return SimpleNamespace(type="text", text=text, citations=citations or None)


class FakeClient:
    """Fake anthropic client: parse() returns a ParsedRequest, create() returns text blocks."""

    def __init__(self, parsed=None, blocks=None, stop_reason="end_turn"):
        self.parsed = parsed
        self.blocks = blocks or [text_block("A fine plan.")]
        self.stop_reason = stop_reason
        self.created = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse, create=self._create))

    def _parse(self, **kwargs):
        return SimpleNamespace(parsed_output=self.parsed, stop_reason="end_turn")

    def _create(self, **kwargs):
        self.created.append(kwargs)
        return SimpleNamespace(content=self.blocks, stop_reason=self.stop_reason)


MAX = ParsedRequest(
    is_pet_care_request=True,
    available_minutes=45,
    clarification_question=None,
    pets=[
        ParsedPet(
            name="Max", species="dog", age=3, special_needs=["hip issues"],
            tasks=[
                ParsedTask(description="Gentle walk", duration_minutes=20, priority="high",
                           frequency="daily", category="walk", time=None),
                ParsedTask(description="Breakfast", duration_minutes=10, priority="high",
                           frequency="daily", category="feeding", time=None),
            ],
        )
    ],
)


def test_emergency_skips_the_api():
    client = FakeClient(parsed=MAX)
    result = run_pipeline("My dog ate chocolate", client=client)
    assert result.status == "emergency"
    assert client.created == []


def test_full_plan_with_cited_explanation():
    blocks = [text_block("Short walks help sore hips.", cited_docs=[0]), text_block(" Enjoy!")]
    result = run_pipeline("Max ...", client=FakeClient(parsed=MAX, blocks=blocks), plan_date=TODAY)
    assert result.status == "plan"
    assert [task.description for _, task in result.scheduler.plan] == ["Breakfast", "Gentle walk"]
    assert result.documents[0].doc_id == "dog_joint_care"
    assert result.explanation.text == "Short walks help sore hips.[1] Enjoy!"
    assert result.explanation.sources[0].doc_id == "dog_joint_care"


def test_documents_are_sent_with_citations_enabled():
    client = FakeClient(parsed=MAX)
    run_pipeline("Max ...", client=client, plan_date=TODAY)
    content = client.created[0]["messages"][0]["content"]
    documents = [block for block in content if block["type"] == "document"]
    assert documents and all(block["citations"] == {"enabled": True} for block in documents)
    assert "hip issues" in content[-1]["text"]  # the pet's special needs reach Claude


def test_explanation_can_be_skipped():
    client = FakeClient(parsed=MAX)
    result = run_pipeline("Max ...", explain=False, client=client, plan_date=TODAY)
    assert result.status == "plan" and result.explanation is None
    assert client.created == []


def test_dosing_explanation_is_blocked():
    client = FakeClient(parsed=MAX, blocks=[text_block("Give Max 50 mg of carprofen.")])
    result = run_pipeline("Max ...", client=client, plan_date=TODAY)
    assert result.explanation.blocked
    assert "mg" not in result.explanation.text


def test_explainer_refusal_keeps_the_plan():
    client = FakeClient(parsed=MAX, stop_reason="refusal")
    result = run_pipeline("Max ...", client=client, plan_date=TODAY)
    assert result.status == "plan" and result.scheduler.plan
    assert result.explanation is None
    assert "couldn't explain" in result.explanation_error


def test_missing_budget_returns_clarify():
    no_time = MAX.model_copy(update={"available_minutes": None})
    result = run_pipeline("Max ...", client=FakeClient(parsed=no_time))
    assert result.status == "clarify"
    assert any("time" in question.lower() for question in result.questions)


def test_citation_numbers_follow_first_use():
    scheduler = run_pipeline("Max ...", explain=False, client=FakeClient(parsed=MAX), plan_date=TODAY).scheduler
    docs = [SimpleNamespace(text="a", title="A"), SimpleNamespace(text="b", title="B")]
    blocks = [text_block("B first.", [1]), text_block(" A second.", [0]), text_block(" B again.", [1])]
    explanation = explain_plan(scheduler, docs, client=FakeClient(blocks=blocks))
    assert explanation.text == "B first.[1] A second.[2] B again.[1]"
    assert [d.title for d in explanation.sources] == ["B", "A"]
