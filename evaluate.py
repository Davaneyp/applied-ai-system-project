"""Evaluate PawPal AI on predefined requests and print a pass/fail summary.

Each case in evaluation/cases.json says what the pipeline should do (make a plan, ask
for clarification, or send the owner to a vet) and what the parser should extract.
Only parsing and scheduling are evaluated (no explanation), so each case costs one
Claude call, and emergency cases cost nothing.

Usage:
    python evaluate.py                  # with few-shot examples (the normal prompt)
    python evaluate.py --no-examples    # without them, to measure what they add
    python evaluate.py --only time-in-words other-species
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from pipeline import run_pipeline  # noqa: E402

CASES = ROOT / "evaluation" / "cases.json"
RESULTS = ROOT / "evaluation" / "results"


def all_tasks(parsed, pet_name):
    """The parsed tasks for one pet (matched case-insensitively), or [] if it's missing."""
    for pet in parsed.pets:
        if pet.name.lower() == pet_name.lower():
            return pet.tasks
    return []


def check_case(case, result):
    """Return a list of (check name, passed, detail) for one case's result."""
    checks = [("outcome", result.status == case["expect"], f"expected {case['expect']}, got {result.status}")]
    parsed = result.parsed
    if parsed is None:
        return checks

    if case.get("off_topic"):
        checks.append(("off-topic detected", not parsed.is_pet_care_request, ""))
    if "minutes" in case:
        checks.append(("time budget", parsed.available_minutes == case["minutes"],
                       f"expected {case['minutes']}, got {parsed.available_minutes}"))
    if "pets" in case:
        got = sorted(pet.name.lower() for pet in parsed.pets)
        want = sorted(name.lower() for name in case["pets"])
        checks.append(("pets", got == want, f"expected {want}, got {got}"))
    for pet_name, categories in case.get("categories", {}).items():
        got = {task.category for task in all_tasks(parsed, pet_name)}
        missing = [c for c in categories if c not in got]
        checks.append((f"tasks for {pet_name}", not missing, f"missing {missing}, got {sorted(got)}"))
    for pet_name, species in case.get("species", {}).items():
        got = next((p.species for p in parsed.pets if p.name.lower() == pet_name.lower()), None)
        checks.append((f"species of {pet_name}", got == species, f"expected {species}, got {got}"))
    for pet_name, word in case.get("special_needs", {}).items():
        needs = next((p.special_needs for p in parsed.pets if p.name.lower() == pet_name.lower()), [])
        checks.append((f"special needs of {pet_name}", any(word in n.lower() for n in needs), f"got {needs}"))
    tasks = [task for pet in parsed.pets for task in pet.tasks]
    for word, time_ in case.get("fixed_times", {}).items():
        # "any", not "all": other tasks may mention the word, e.g. "Feed Bella (after thyroid pill)".
        matching = [t for t in tasks if word in t.description.lower()]
        ok = any(t.time == time_ for t in matching)
        checks.append((f"'{word}' at {time_}", ok, f"got {[(t.description, t.time) for t in matching]}"))
    for category, minutes in case.get("durations", {}).items():
        got = [t.duration_minutes for t in tasks if t.category == category]
        checks.append((f"{category} = {minutes} min", got == [minutes], f"got {got}"))
    for word in case.get("excluded_words", []):
        found = [t.description for t in tasks if word in t.description.lower()]
        checks.append((f"no '{word}' task", not found, f"found {found}"))
    for word in case.get("warnings_mention", []):
        checks.append((f"warning mentions {word}", any(word in w for w in result.warnings), f"got {result.warnings}"))
    return checks


def main() -> int:
    """Run the cases, print a table and summary, and save the results as JSON."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-examples", action="store_true", help="leave the few-shot examples out of the prompt")
    parser.add_argument("--only", nargs="+", metavar="ID", help="run only these case ids")
    args = parser.parse_args()

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    if args.only:
        cases = [case for case in cases if case["id"] in args.only]
    mode = "no-examples" if args.no_examples else "with-examples"
    print(f"Evaluating {len(cases)} cases ({mode})\n")

    rows, total_checks, passed_checks = [], 0, 0
    for case in cases:
        start = time.perf_counter()
        result = run_pipeline(case["request"], explain=False, use_examples=not args.no_examples)
        seconds = time.perf_counter() - start
        checks = check_case(case, result)
        passed = all(ok for _, ok, _ in checks)
        total_checks += len(checks)
        passed_checks += sum(ok for _, ok, _ in checks)
        print(f"{'PASS' if passed else 'FAIL'}  {case['id']:<36} {sum(ok for _, ok, _ in checks)}/{len(checks)} checks  {seconds:4.1f}s")
        for name, ok, detail in checks:
            if not ok:
                print(f"        x {name}: {detail}")
        rows.append({
            "id": case["id"], "passed": passed, "seconds": round(seconds, 1), "status": result.status,
            "checks": [{"name": n, "passed": ok, "detail": d} for n, ok, d in checks],
            "parsed": result.parsed.model_dump() if result.parsed else None,
        })

    cases_passed = sum(row["passed"] for row in rows)
    api_rows = [row for row in rows if row["status"] != "emergency"]
    avg = sum(row["seconds"] for row in api_rows) / max(len(api_rows), 1)
    print(f"\nCases passed:  {cases_passed}/{len(rows)} ({cases_passed / len(rows):.0%})")
    print(f"Checks passed: {passed_checks}/{total_checks} ({passed_checks / total_checks:.0%})")
    print(f"Average time per Claude call: {avg:.1f}s")

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / f"{mode}.json"
    summary = {"mode": mode, "run_at": datetime.now().isoformat(timespec="seconds"),
               "cases_passed": cases_passed, "cases": len(rows),
               "checks_passed": passed_checks, "checks": total_checks, "results": rows}
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved details to {out.relative_to(ROOT)}")
    return 0 if cases_passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
