"""The Week 4 reproducible experiment suite.

From the repository root: py -3 -m scripts.run_benchmarks
"""

import argparse
from pathlib import Path

from smartschedule.benchmarks import run_experiments, save_results
from smartschedule.data_loader import load_catalog

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run SmartSchedule AI benchmarks"
    )
    parser.add_argument("--seed", type=int, default=3106)
    parser.add_argument(
        "--instances",
        type=int,
        default=20,
        help="Normal scenarios per course size (default: 20)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "results",
    )
    args = parser.parse_args()

    catalog = load_catalog(
        ROOT / "data" / "courses.json"
    )
    manifest, detail, summary = run_experiments(
        catalog,
        seed=args.seed,
        per_size=args.instances,
    )

    save_results(
        args.output,
        manifest,
        detail,
        summary,
        args.seed,
        args.instances,
    )

    print(
        f"Seed: {args.seed}; normal scenarios: "
        f"{args.instances} each for 4, 6, 8 courses"
    )
    print("Additional impossible cases: 1 per course size")
    print(
        f"Scenarios with valid original schedules: {len(manifest)}"
    )
    print(f"Individual solver runs: {len(detail)}")
    print(
        f"Saved scenario manifest and CSV files to: {args.output}"
    )

    print(
        "\nNORMAL SCENARIOS AFTER DISRUPTION "
        "(lower penalty/changes/attempts is better)"
    )
    print(
        f"{'N':>2}  {'Method':<27} {'Found':>7} "
        f"{'Avg ms':>9} {'Attempts':>10} "
        f"{'Penalty':>9} {'Changes':>9}"
    )

    for row in summary:
        if (
            row["kind"] != "normal"
            or row["phase"] != "disrupted"
        ):
            continue

        def number(value, digits=1):
            return (
                "n/a" if value is None
                else f"{value:.{digits}f}"
            )

        print(
            f"{row['course_count']:>2}  "
            f"{row['method']:<27} "
            f"{row['found']:>2}/{row['instances']:<4} "
            f"{number(row['avg_elapsed_ms'], 3):>9} "
            f"{number(row['avg_assignments']):>10} "
            f"{number(row['avg_penalty']):>9} "
            f"{number(row['avg_changed_courses']):>9}"
        )

    impossible = [
        r for r in detail
        if r["kind"] == "impossible"
        and r["phase"] == "disrupted"
    ]
    rejected = sum(not r["found"] for r in impossible)

    print(
        f"\nDeliberately impossible cases correctly rejected: "
        f"{rejected}/{len(impossible)} solver runs"
    )
    print(
        "Impossible-case outcomes are recorded separately "
        "in benchmark_summary.csv."
    )
    print(
        "Runtimes are measurements on this machine, "
        "not deterministic seed outputs."
    )


if __name__ == "__main__":
    main()
