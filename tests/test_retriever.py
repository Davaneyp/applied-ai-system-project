"""Tests for the knowledge base retriever (no API calls)."""

import pytest

from pawpal_system import Owner, Pet, Task
from retriever import load_documents, search

DOCS = load_documents()


def owner_with(*pets):
    owner = Owner(name="you", available_minutes=60)
    for pet in pets:
        owner.add_pet(pet)
    return owner


def pet(name, species, age=3, needs=(), tasks=()):
    p = Pet(name, species, age, list(needs))
    for description, category in tasks:
        p.add_task(Task(description, 10, category=category))
    return p


def ids(owner):
    return [doc.doc_id for doc in search(owner, documents=DOCS)]


def test_every_document_has_front_matter():
    assert len(DOCS) >= 10
    for doc in DOCS:
        assert doc.title and doc.text and doc.tags
        assert doc.species in ("dog", "cat", "any")


def test_special_need_ranks_first():
    max_ = pet("Max", "dog", 3, ["hip issues"], [("Walk", "walk"), ("Breakfast", "feeding")])
    assert ids(owner_with(max_))[0] == "dog_joint_care"


def test_condition_documents_need_the_condition():
    # A young dog with a pill and breakfast must not get the senior or diabetes documents.
    rex = pet("Rex", "dog", 3, [], [("Heartworm pill", "meds"), ("Breakfast", "feeding")])
    result = ids(owner_with(rex))
    assert "senior_pets" not in result
    assert "diabetes_routine" not in result
    assert "medication_routines" in result


def test_age_triggers_senior_and_young_documents():
    old = pet("Biscuit", "dog", 9, [], [("Walk", "walk")])
    pup = pet("Pepper", "dog", 1, [], [("Walk", "walk")])
    assert "senior_pets" in ids(owner_with(old))
    assert "puppies" in ids(owner_with(pup))


def test_species_filter():
    luna = pet("Luna", "cat", 4, [], [("Feed Luna", "feeding"), ("Play", "enrichment")])
    result = ids(owner_with(luna))
    assert result  # cats still get documents
    assert not any(doc_id.startswith("dog_") for doc_id in result)


def test_multiple_pets_are_combined_without_duplicates():
    biscuit = pet("Biscuit", "dog", 8, ["diabetic"], [("Insulin", "meds"), ("Breakfast", "feeding")])
    pepper = pet("Pepper", "dog", 1, ["super energetic"], [("Long run", "walk")])
    result = ids(owner_with(biscuit, pepper))
    assert "diabetes_routine" in result and "high_energy_dogs" in result
    assert len(result) == len(set(result))


@pytest.mark.parametrize("max_docs", [1, 2, 4])
def test_max_docs_is_respected(max_docs):
    biscuit = pet("Biscuit", "dog", 8, ["diabetic", "arthritis"], [("Insulin", "meds"), ("Walk", "walk")])
    assert len(search(owner_with(biscuit), max_docs=max_docs, documents=DOCS)) <= max_docs


def test_unrelated_pet_gets_no_documents():
    rock = pet("Rocky", "other", 2, [], [("Mist the tank", "general")])
    assert ids(owner_with(rock)) == []
