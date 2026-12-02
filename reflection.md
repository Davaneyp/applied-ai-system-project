# Reflection: AI Collaboration and System Design

> **TODO (Davaney): write this in your own words.** This file is an outline. The rubric grades *your* reflection, so replace each prompt and the notes under it with your own thinking. The notes are facts from the project to jog your memory; [ai_interactions.md](ai_interactions.md) has more detail. Delete this box when you're done.

## How I Used AI During Development

*Prompt: How did you use AI for prompting, debugging, and design? What did you hand to the AI, and what did you keep for yourself?*

Notes:
- Used Claude Code to plan the folder structure, draw the diagrams, write the parser, guardrails, retriever, explainer, UI, tests, and documentation drafts.
- Used it to check the project against the Project 4 rubric and reorder the work.
- Debugging came from real runs: the first live run found the duplicate "How much time" question.
- Your decisions: the problem, extending PawPal+, choosing Claude, signing in instead of using an API key, reviewing each change.

## A Suggestion I Accepted

*Prompt: Describe one AI suggestion you accepted and why it was a good idea.*

Possible examples:
- Keeping scheduling in tested Python code and only using Claude for language (the LLM never decides whether a plan fits).
- Using structured outputs so the parser always returns valid JSON, while still validating it in `build_owner`.
- Signing in with `ant auth login` instead of storing an API key in the project.

## A Suggestion I Rejected or Revised

*Prompt: Describe at least one AI suggestion you rejected or revised, and why.*

Possible examples:
- The name "PawPilot" was suggested; you kept "PawPal AI".
- The first retriever gave a 3-year-old dog the senior pets document; it was revised with `requires:` conditions.
- The first dose-screening rule blocked harmless text like "1 pill"; it was narrowed.
- An AI-written test and an evaluation check were wrong, not the code. Reading the code showed it.

## System Limitations

*Prompt: What are the system's limitations?*

Notes:
- Keyword emergency detection flags "seizure medication" as an emergency (expected failure in the tests) and could miss unusual phrasing.
- The day starts at a fixed time unless set; "before work" isn't understood.
- The knowledge base is small and written for this project, not taken from veterinary sources.
- A plan with an explanation takes 10 to 16 seconds (two Claude calls), slower than the 10-second goal.
- The evaluation set has only 15 cases, written by you.
- The few-shot examples didn't improve accuracy on the evaluation set, only consistency of style.

## Future Improvements

*Prompt: What would you improve next?*

Ideas:
- Ask Claude to classify urgency, keeping the keyword check as a backup.
- Extract a start time from the request.
- Replace the knowledge base with documents from real veterinary sources, with links.
- Grow the evaluation set and include real requests from other people.
- Run the two Claude calls faster, for example by streaming the explanation.

## What I Learned

*Prompt: What did you learn about building AI systems, and about working with an AI collaborator?*
