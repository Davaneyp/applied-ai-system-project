# Model Card: PawPal AI

## Overview

| | |
|---|---|
| **System** | PawPal AI, a pet care planner that turns a plain-language request into a daily plan |
| **Model** | Anthropic Claude Opus 5.5 (`claude-opus-5-5`), effort `medium`, through the `anthropic` Python SDK |
| **AI tasks** | 1. Extract pets, tasks, and the time budget from the request (structured outputs). 2. Explain the finished plan with tips cited from a knowledge base (citations). |
| **Not done by the AI** | Scheduling, time budgets, conflict detection, and all safety checks are deterministic Python code. |
| **Refusals** | Server-side fallback is enabled: if Claude declines, the API retries on a fallback model. If the whole chain declines, the user gets a plain message. |

## Intended Use

**For:** pet owners planning routine daily care for dogs, cats, and other common pets.

**Not for:** medical diagnosis, medication dosing, or emergencies. Emergency phrases are caught before the AI is called and the owner is told to contact a vet. Explanations that contain medication doses are withheld.

## Knowledge Base

13 short Markdown documents in [data/knowledge_base/](../data/knowledge_base/) covering exercise, joint care, senior pets, puppies, high-energy dogs, diabetes routines, medication routines, feeding (dogs and cats), litter boxes, cat play, grooming, and healthy weight.

The documents were written for this project from general pet care guidance. They are not copied from veterinary sources and are not veterinary advice. Each has a species (`dog`, `cat`, or `any`), tags, and, for condition-specific documents, `requires:` tags.

## Retrieval (RAG Enhancement)

[src/retriever.py](../src/retriever.py) maps each pet's special needs, age, and tasks onto the documents' tag vocabulary (for example, "hip issues" maps to `joint`, and "diabetic" or "insulin" maps to `diabetes`). Special needs and age count for more than everyday tasks. Condition-specific documents (senior, diabetes, joint care, puppies, high energy, weight) are only considered when the pet actually has that condition. Up to 4 documents are passed to Claude with citations enabled.

**A bug found while building it:** the first version gave the senior pets document to Max, a 3-year-old dog, because generic tags like `exercise` and `feeding` matched. The same flaw would have given the diabetes document to any dog with a pill and breakfast. Adding `requires:` conditions fixed this, and [tests/test_retriever.py](../tests/test_retriever.py) now checks it.

### Before and After Retrieval

The same two-dog request, with the PawPal+ rule-based explanation (before) and the RAG explanation (after):

**Before (PawPal+ `explain_plan` only):**

> Tasks with a set time keep it; the rest fill the open gaps by priority (high first), then shorter tasks first.
> Skipped (not enough time left): Long run for Pepper (45 min), Training session for Pepper (15 min)

**After (retrieved documents + Claude with citations):**

> A few tips: diabetic dogs' insulin is usually given on a schedule your vet sets that is tied to meals, often with or right after food[1]. Since insulin comes before breakfast here, please confirm the timing with your vet and follow their instructions. For Pepper, a puzzle feeder or food-stuffed toy, or a "sniff walk"[2] can help. Puppy training works best in short sessions of about five to ten minutes[3], so a shorter session might fit.

**What retrieval added:**

| | Before | After |
|---|---|---|
| Insulin scheduled 30 minutes before breakfast | Not noticed | Flagged, with advice to confirm timing with the vet (no dosing advice) |
| Pepper's run skipped | Listed as skipped | Suggests shorter alternatives that fit a busy day |
| Max (hip issues) walked right after breakfast | Not noticed | Suggests a gentle walk or walking before breakfast, citing the bloat guidance |
| Sources | None | Every tip cites a document |

## Specialization: Few-Shot Examples

The parser prompt has rules plus two worked examples ([src/ai_parser.py](../src/ai_parser.py)). `use_examples=False` removes the examples. Both versions were run on the 15 evaluation cases on 2026-11-29 (one run each).

### Correctness

| | Cases passed | Checks passed | Average time per call |
|---|---|---|---|
| With examples | 15/15 | 56/56 | 2.8 s |
| Without examples | 15/15 | 56/56 | 2.9 s |

The examples **made no difference to correctness** on this set. The prompt's written rules (how to convert times, estimate durations, and assign priorities) were enough on their own.

### Output Style

Across the 27 tasks extracted from the plan cases, the outputs differed measurably:

| Measure | With examples | Without examples |
|---|---|---|
| Average task description length | 11.3 characters | 14.5 characters |
| Descriptions with notes in parentheses, e.g. "Fluids for kidney disease", "Scoop litter box (shared with Ziggy)" | 1 | 4 |
| Identical descriptions shared by two pets, e.g. "Evening feeding" for both cats | 1 | 2 |
| Total minutes estimated across all tasks | 335 | 350 |

With the examples, task names were shorter and more consistent, and more often named the pet ("Feed Oreo" rather than "Evening feeding"), which makes a multi-pet plan easier to read. Without them, Claude added notes inside task names, and its duration estimates were slightly longer (Max's gentle walk: 20 minutes with examples, 30 without).

**Caveats:** this is one run per mode on a small set. The first evaluation case is very close to the prompt's first example, so its "with examples" output partly copies the example. A fair conclusion is that the few-shot examples improve consistency of style, not accuracy.

## Evaluation

[evaluate.py](../evaluate.py) runs 15 cases from [evaluation/cases.json](../evaluation/cases.json): 9 that should produce a plan, 4 that should ask for clarification (missing time budget, a vague request, a prompt injection, an off-topic question), and 2 emergencies. Checks include the outcome, the time budget, the pets found, species, special needs, task categories, fixed times, stated durations, warnings, and tasks that must be left out (for example, a dental cleaning "next Tuesday"). Detailed results are saved in [evaluation/results/](../evaluation/results/).

**A bug in the evaluation itself:** in the first run, one case failed because the check for "pill at 08:00" also matched the task "Feed Bella (after thyroid pill)", which Claude had correctly left without a fixed time. The check was wrong, not Claude, and was fixed to require that at least one matching task has the time.

## Limitations and Risks

- Emergency detection uses keyword patterns, so it can both miss emergencies phrased in unexpected ways and wrongly flag routine care ("seizure medication").
- Explanations sometimes run a little longer than the 120 words the prompt asks for.
- The knowledge base is small, general, and written for this project. Advice outside it is intentionally not given.
- Claude's wording varies between runs. The plan itself does not, because it is computed by Python code.
- The evaluation set is small (15 cases) and was written by the developer, so it may share the developer's blind spots.
