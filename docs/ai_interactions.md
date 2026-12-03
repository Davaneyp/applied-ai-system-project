# AI Interactions

This project was built with **Claude Code** (Anthropic's coding assistant) as a collaborator. This log records the key interactions: what was asked, what the AI produced, and what was decided. Each entry is marked **Accepted**, **Revised**, or **Rejected**.

## Planning and Design

### 1. Project idea and name (2026-11-15)
- **Asked:** names for extending PawPal+ into an applied AI system, and what the system would do.
- **AI suggested:** names including PawPilot, PawPlanner, and PetSense, and a design where an LLM parses plain language, the existing scheduler does the reasoning, and retrieval grounds the advice.
- **Decision:** the design was **accepted**. The suggested name "PawPilot" was **not used**; the project kept the name "PawPal AI".

### 2. Repository structure (2026-11-22)
- **Asked:** a professional folder structure with `assets/` and a Mermaid architecture diagram in `diagrams/`.
- **AI produced:** the `src/`, `tests/`, `data/`, `docs/` layout, copied the PawPal+ scheduler and its tests, and drew the first architecture diagram.
- **Decision:** **Accepted.**

### 3. Architecture diagram layout (2026-11-22)
- **AI produced:** a first diagram with arrows looping back to the UI.
- **Problem found:** when rendered, the layout was tangled and the flow ran upward.
- **Decision:** **Revised.** The diagram was redrawn so data flows top to bottom.

### 4. Choosing the LLM provider (2026-11-22)
- **Asked:** which LLM provider to use.
- **AI suggested:** Claude, because structured outputs guarantee valid JSON for the guardrails and citations support source-backed explanations. It disclosed that it is itself made by Anthropic and suggested checking whether the course required a provider.
- **Decision:** **Accepted.**

### 5. Checking the rubric (2026-11-22)
- **Asked:** compare the project against the Project 4 rubric.
- **AI produced:** an item-by-item status table and noted the rubric expects `README.md`, `model_card.md`, and `ai_interactions.md` by name.
- **Decision:** **Accepted**, and the build order was changed to match.

## Implementation

### 6. Guardrails and parser (2026-11-22)
- **AI produced:** `guardrails.py` (four checks) and `ai_parser.py` (Claude with structured outputs, few-shot examples, error handling), with tests that use a fake client so no API calls are needed.
- **Revised during review:** the first dose-screening pattern also matched counts like "1 pill", which owners write in their own tasks. It was narrowed to measured doses (mg, ml, cc).
- **Revised during testing:** one AI-written test assumed the wrong tie-breaking rule in the scheduler and failed. Reading the scheduler showed the test was wrong, not the code.

### 7. Connecting to Claude (2026-11-29)
- **AI suggested:** signing in with the `ant` CLI instead of storing an API key in `.env`, because nothing secret is stored in the project.
- **Problem:** the install instructions shown were for Linux and didn't work on Windows.
- **AI did:** found the Windows build in the official release, verified its checksum, and installed it. The sign-in itself was done by hand in the browser.
- **Decision:** **Accepted.**

### 8. First live run (2026-11-29)
- **Found:** when the time budget was missing, Claude asked for it and so did `build_owner`, so the question appeared twice. Plans also said "Daily plan for Owner".
- **Decision:** **Revised.** The duplicate was removed (with a regression test) and the wording changed to "Daily plan for you".
- **Noted:** the plan always starts at 8:00, even for "before work" requests. Kept as a known limitation; a start-time setting was added to the UI and CLI.

### 9. Knowledge base sources (2026-11-29)
- **AI's choice:** write the knowledge base from general pet care guidance and label it that way, instead of citing ASPCA or AVMA pages it had not read.
- **Why:** made-up citations would be worse than no citations. The README and model card say the documents are not veterinary advice.

### 10. Retriever (2026-11-29)
- **Problem found by testing:** Max, a 3-year-old dog, was given the senior pets document because generic tags (`exercise`, `feeding`) matched. The same flaw would have given the diabetes document to any dog with a pill and breakfast.
- **Decision:** **Revised.** Condition-specific documents now declare `requires:` tags and are only used when the pet has that condition. A test checks this.

### 11. Evaluation script (2026-11-29)
- **Found:** one case failed because the check for "pill at 08:00" also matched "Feed Bella (after thyroid pill)". Claude's output was right; the check was wrong.
- **Decision:** **Revised** the check.
- **Result:** with and without few-shot examples, all 15 cases passed. The AI reported this honestly instead of presenting the examples as an accuracy improvement, and measured the style differences instead (see `model_card.md`).

### 12. Streamlit UI (2026-11-29)
- **AI produced:** `app.py` with example requests, a start-time setting, and an explanation toggle, plus UI tests using Streamlit's `AppTest`.
- **Fixed:** a deprecated `use_container_width` parameter, and a UI test that timed out on first load.

## What Stayed Human

- Choosing the problem and deciding to extend PawPal+.
- Choosing the provider and the sign-in method, and doing the sign-in.
- Reviewing each change and deciding what to accept.
- The reflection in [reflection.md](reflection.md).
