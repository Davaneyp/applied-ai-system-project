# Contributing to PawPal AI

Thanks for your interest. PawPal AI is a course project, but issues and pull requests are welcome.

## Set up

Follow [Setup in the README](README.md#setup). You need Python 3.11 or newer. The tests don't call Claude, so you can work on most of the code without signing in.

## Before you open a pull request

1. **Run the tests.** `pytest` should report every test passing apart from the 2 expected failures (`xfail`), which document known limitations.
2. **Add tests for new behavior.** Code that calls Claude is tested with the fake clients in [tests/test_ai_parser.py](tests/test_ai_parser.py) and [tests/test_pipeline.py](tests/test_pipeline.py), so the tests stay free and repeatable.
3. **If you change a prompt, the parser, or the retriever**, run `python evaluate.py` (it calls Claude, about 30 seconds) and say in the pull request whether the results changed.
4. **Keep the diagrams current.** If you change how the parts connect, update the Mermaid files in [diagrams/](diagrams/) and run `python docs/render_diagrams.py`.

## Guidelines

- **The scheduler decides; Claude doesn't.** Time budgets, priorities, and conflicts stay in tested Python code ([src/pawpal_system.py](src/pawpal_system.py)). Claude only turns language into data and explains the result.
- **Check AI output before using it.** Anything Claude returns goes through [src/guardrails.py](src/guardrails.py) before the scheduler or the user sees it.
- **No medical advice.** Don't add features that diagnose, give doses, or replace a vet. Knowledge base documents must be general guidance and must not cite sources that weren't actually used.
- **Never commit secrets or personal data.** `.env` is git-ignored. Use made-up pets and owners in tests, examples, and evaluation cases.
- **Write small commits** with a message that says what changed and why.

## Reporting a problem

Open an issue with the request you typed, what you expected, and what happened. Remove anything personal first.
