"""Retriever: finds the knowledge base documents that matter for a specific owner's pets.

Each document in data/knowledge_base/ has front matter with a species ("dog", "cat",
or "any") and tags drawn from a small vocabulary. A pet's special needs, age, and tasks
are mapped onto the same vocabulary, and documents are ranked by how many tags match.
Special needs and age count more than everyday tasks, so a dog with hip problems gets
the joint care document ahead of the general feeding one.

Condition-specific documents also list `requires:` tags. They are only considered when
the pet really has that need (from its special needs or age), so a young dog that gets
breakfast and a pill never receives the senior or diabetes document.

This is a simple keyword index rather than embeddings: with a dozen short documents it
is fast, free, needs no extra dependencies, and its choices are easy to explain and test.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from pawpal_system import Owner, Pet

KNOWLEDGE_BASE = Path(__file__).resolve().parent.parent / "data" / "knowledge_base"

NEED_WEIGHT = 5  # special needs and age: the reason a pet needs tailored advice
TASK_WEIGHT = 2  # task categories and descriptions: useful but generic
MIN_SCORE = 4    # below this, a document is too loosely related to be worth citing

# Words owners (or the parser) use, mapped to the tag vocabulary in the documents.
SYNONYMS = {
    "hip": ["joint", "mobility"], "hips": ["joint", "mobility"], "joint": ["joint"], "joints": ["joint"],
    "dysplasia": ["joint", "mobility"], "arthritis": ["joint", "mobility"], "arthritic": ["joint", "mobility"],
    "limp": ["joint", "mobility"], "limping": ["joint", "mobility"], "stiff": ["joint", "mobility"],
    "diabetes": ["diabetes"], "diabetic": ["diabetes"], "insulin": ["diabetes", "medication"],
    "meds": ["medication"], "medication": ["medication"], "medicine": ["medication"], "pill": ["medication"],
    "pills": ["medication"], "supplement": ["medication"], "drops": ["medication"], "fluids": ["medication"],
    "overweight": ["weight"], "obese": ["weight"], "weight": ["weight"], "diet": ["feeding", "weight"],
    "energetic": ["energy"], "energy": ["energy"], "hyper": ["energy"], "active": ["energy"],
    "walk": ["walk", "exercise"], "run": ["run", "exercise"], "exercise": ["exercise"], "fetch": ["exercise"],
    "feeding": ["feeding"], "feed": ["feeding"], "breakfast": ["feeding"], "dinner": ["feeding"],
    "food": ["feeding"], "meal": ["feeding"], "hay": ["feeding"],
    "training": ["training"], "train": ["training"],
    "play": ["play"], "toy": ["play"], "enrichment": ["enrichment"], "puzzle": ["enrichment"],
    "litter": ["litter"], "grooming": ["grooming"], "brush": ["grooming"], "brushing": ["grooming"],
    "nails": ["grooming"], "senior": ["senior"], "elderly": ["senior"], "old": ["senior"],
    "puppy": ["young"], "kitten": ["young"],
}
CATEGORY_TAGS = {
    "walk": ["walk", "exercise"], "feeding": ["feeding"], "meds": ["medication"],
    "enrichment": ["enrichment", "play"], "grooming": ["grooming"], "general": [],
}
SENIOR_AGE = {"dog": 8, "cat": 10}


@dataclass
class Document:
    """One knowledge base document and, after a search, its relevance score."""

    doc_id: str
    title: str
    species: str
    tags: set[str]
    source: str
    text: str
    requires: set[str] = field(default_factory=set)
    score: int = 0
    matched: list[str] = field(default_factory=list)


def load_documents(folder: Path = KNOWLEDGE_BASE) -> list[Document]:
    """Read every .md file in the knowledge base, parsing its front matter."""
    documents = []
    for path in sorted(folder.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        match = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
        if not match:
            raise ValueError(f"{path.name} is missing front matter")
        meta = dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
        meta = {key.strip(): value.strip() for key, value in meta.items()}
        documents.append(
            Document(
                doc_id=path.stem,
                title=meta["title"],
                species=meta["species"],
                tags=_tag_set(meta["tags"]),
                source=meta.get("source", ""),
                text=match.group(2).strip(),
                requires=_tag_set(meta.get("requires", "")),
            )
        )
    return documents


def pet_terms(pet: Pet) -> dict[str, int]:
    """Map a pet's needs, age, and tasks onto document tags, with a weight for each tag."""
    weights: dict[str, int] = {}

    def add(tags: list[str], weight: int) -> None:
        for tag in tags:
            weights[tag] = max(weights.get(tag, 0), weight)

    for need in pet.special_needs:
        for word in _words(need):
            add(SYNONYMS.get(word, []), NEED_WEIGHT)
    if pet.species in SENIOR_AGE and pet.age >= SENIOR_AGE[pet.species]:
        add(["senior"], NEED_WEIGHT)
    if 0 < pet.age <= 1:
        add(["young"], NEED_WEIGHT)

    for task in pet.tasks:
        add(CATEGORY_TAGS.get(task.category, []), TASK_WEIGHT)
        for word in _words(task.description):
            add(SYNONYMS.get(word, []), TASK_WEIGHT)
    return weights


def search(owner: Owner, max_docs: int = 4, documents: list[Document] | None = None) -> list[Document]:
    """Return up to max_docs documents most relevant to the owner's pets, best first."""
    documents = documents if documents is not None else load_documents()
    best: dict[str, Document] = {}
    for pet in owner.pets:
        weights = pet_terms(pet)
        needs = {tag for tag, weight in weights.items() if weight == NEED_WEIGHT}
        for doc in documents:
            if doc.species not in (pet.species, "any"):
                continue
            if doc.requires and not doc.requires & needs:
                continue
            matched = sorted(tag for tag in doc.tags if tag in weights)
            score = sum(weights[tag] for tag in matched)
            if score >= MIN_SCORE and score > best.get(doc.doc_id, doc).score:
                best[doc.doc_id] = Document(**{**doc.__dict__, "score": score, "matched": matched})
    ranked = sorted(best.values(), key=lambda doc: (-doc.score, doc.doc_id))
    return ranked[:max_docs]


def _tag_set(text: str) -> set[str]:
    """Parse a comma-separated tag list from front matter."""
    return {tag.strip() for tag in text.split(",") if tag.strip()}


def _words(text: str) -> list[str]:
    """Lowercase words in text, e.g. 'Hip issues!' -> ['hip', 'issues']."""
    return re.findall(r"[a-z]+", text.lower())
