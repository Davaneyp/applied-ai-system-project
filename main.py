"""Run the PawPal AI pipeline from the command line.

Usage:
    python main.py "Max is a 3 year old lab with hip issues. I have 45 minutes this morning..."
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ai_parser import ParseError, parse_request  # noqa: E402
from guardrails import build_owner, check_plan, check_request  # noqa: E402
from pawpal_system import Scheduler  # noqa: E402


def run(text: str) -> int:
    """Check, parse, validate, and schedule one request; print the result. Returns an exit code."""
    request_check = check_request(text)
    if not request_check.ok:
        print(request_check.message)
        return 1

    try:
        parsed = parse_request(text)
    except ParseError as error:
        print(error)
        return 1

    built = build_owner(parsed)
    if built.needs_clarification:
        print("I need a bit more information:")
        for issue in built.issues:
            print(f"  - {issue}")
        return 1

    scheduler = Scheduler(built.owner)
    scheduler.generate_plan()
    print(scheduler.explain_plan())

    notes = built.issues + check_plan(scheduler)
    if notes:
        print("\nNotes:")
        for note in notes:
            print(f"  - {note}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(run(" ".join(sys.argv[1:])))
