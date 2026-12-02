"""Run the PawPal AI pipeline from the command line.

Usage:
    python main.py "Max is a 3 year old lab with hip issues. I have 45 minutes this morning..."
    python main.py --start 06:30 "..."      # start the day at 6:30 instead of 8:00
    python main.py --no-explain "..."       # skip the AI explanation (one Claude call instead of two)
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from pipeline import run_pipeline  # noqa: E402


def main() -> int:
    """Parse arguments, run the pipeline, and print the result. Returns an exit code."""
    parser = argparse.ArgumentParser(description="Plan your pets' day from a plain-language request.")
    parser.add_argument("request", nargs="+", help="what your pets need today and how much time you have")
    parser.add_argument("--start", default="08:00", help="when your day starts, as HH:MM (default 08:00)")
    parser.add_argument("--no-explain", action="store_true", help="skip the AI explanation")
    args = parser.parse_args()

    result = run_pipeline(" ".join(args.request), day_start=args.start, explain=not args.no_explain)

    if result.status in ("emergency", "invalid", "error"):
        print(result.message)
        return 1
    if result.status == "clarify":
        print("I need a bit more information:")
        for question in result.questions:
            print(f"  - {question}")
        return 1

    print(result.scheduler.explain_plan())
    notes = result.notes + result.warnings
    if notes:
        print("\nNotes:")
        for note in notes:
            print(f"  - {note}")

    if result.explanation:
        print("\nWhy this plan:")
        print(result.explanation.text)
        if result.explanation.sources:
            print("\nSources:")
            for number, doc in enumerate(result.explanation.sources, start=1):
                print(f"  [{number}] {doc.title} (data/knowledge_base/{doc.doc_id}.md)")
    elif result.explanation_error:
        print(f"\n(No explanation: {result.explanation_error})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
