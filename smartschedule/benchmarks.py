"""Seeded CSP benchmarks comparing generation, regeneration, and repair.

The seed makes *scenarios* reproducible. Wall-clock runtimes depend on the
machine and should not be interpreted as deterministic or universal.
"""

import csv
import json
import platform
import random
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter_ns

from .backtracking import solve_backtracking
from .heuristic_search import solve_mrv_forward_checking
from .models import Course, Meeting, Preferences
from .preference_search import solve_preferred_schedule
from .preferences import score_schedule
from .repair import count_changed_sections, repair_timetable
from .validation import validate_schedule

SEED = 3106
COURSE_SIZES = (4, 6, 8)

RESULT_COLUMNS = (
    "scenario_id", "course_count", "kind", "phase", "disruption_type",
    "method", "found", "valid", "elapsed_ms", "assignments_attempted",
    "preference_penalty", "changed_courses", "branches_pruned",
)

SUMMARY_COLUMNS = (
    "course_count", "kind", "phase", "method", "instances",
    "found", "success_rate_pct", "invalid_outputs", "avg_elapsed_ms",
    "median_elapsed_ms", "avg_assignments", "avg_penalty",
    "avg_changed_courses", "avg_branches_pruned",
)


def generate_scenarios(
    catalog: dict[str, Course],
    seed: int = SEED,
    per_size: int = 20,
    sizes: tuple[int, ...] = COURSE_SIZES,
    include_impossible: bool = True,
) -> list[dict]:
    """Build regular scenarios per size plus optional impossible cases.

    Normal scenarios alternate between removing an assigned section and
    blocking a meeting from the original timetable. Impossible cases remove
    all options from a requested course.
    """
    if (
        per_size < 1
        or not sizes
        or any(size < 1 or size > len(catalog) for size in sizes)
    ):
        raise ValueError("Invalid benchmark course counts or instance count")

    rng = random.Random(seed)
    course_ids = sorted(catalog)
    scenarios: list[dict] = []

    for size in sizes:
        for index in range(per_size + int(include_impossible)):
            impossible = index == per_size
            requested = rng.sample(course_ids, size)
            target = rng.choice(requested)
            days_off = (rng.choice(("Mon", "Tue", "Wed", "Thu", "Fri")),)

            scenarios.append({
                "scenario_id": (
                    f"N{size}-IMP" if impossible
                    else f"N{size}-{index + 1:02d}"
                ),
                "course_count": size,
                "kind": "impossible" if impossible else "normal",
                "disruption_type": (
                    "all_options_unavailable" if impossible else
                    "section_unavailable" if index % 2 == 0 else
                    "blocked_meeting"
                ),
                "courses": requested,
                "target_course": target,
                "early_threshold": rng.choice((540, 600, 660)),
                "days_off": list(days_off),
                "max_gap_minutes": rng.choice((30, 60, 90)),
            })

    return scenarios


def _run_method(
    catalog: dict[str, Course],
    scenario: dict,
    preferences: Preferences,
    method: str,
    phase: str,
    original: dict[str, str] | None,
    unavailable: set[str],
    blocked: tuple[Meeting, ...],
) -> tuple[dict, dict[str, str] | None]:
    """Measure one algorithm and check its output against hard constraints."""
    courses = scenario["courses"]
    start = perf_counter_ns()

    if method == "backtracking":
        result = solve_backtracking(
            catalog, courses, unavailable, blocked
        )
    elif method == "mrv_forward_checking":
        result = solve_mrv_forward_checking(
            catalog, courses, unavailable, blocked
        )
    elif method == "preference_generation":
        result = solve_preferred_schedule(
            catalog, courses, preferences, unavailable, blocked
        )
    elif method == "minimum_disruption_repair":
        if original is None:
            raise ValueError("Repair requires a valid original timetable")
        result = repair_timetable(
            catalog, courses, original, preferences, unavailable, blocked
        )
    else:
        raise ValueError(f"Unknown benchmark method: {method}")

    elapsed_ms = (perf_counter_ns() - start) / 1_000_000
    found = result.schedule is not None

    errors = (
        validate_schedule(
            catalog, courses, result.schedule, unavailable, blocked
        )
        if found else []
    )

    if errors:
        raise AssertionError(
            f"{method} returned an invalid timetable: {errors}"
        )

    penalty = (
        score_schedule(
            catalog, courses, result.schedule, preferences
        ).total
        if found else None
    )

    changes = (
        count_changed_sections(courses, original, result.schedule)
        if found and original is not None and phase == "disrupted"
        else None
    )

    if method == "minimum_disruption_repair" and found:
        if changes != result.changed_courses:
            raise AssertionError(
                "Repair change counter disagrees with schedule"
            )

    if (
        scenario["kind"] == "impossible"
        and phase == "disrupted"
        and found
    ):
        raise AssertionError(
            "A deliberately impossible instance was solved"
        )

    return {
        "scenario_id": scenario["scenario_id"],
        "course_count": scenario["course_count"],
        "kind": scenario["kind"],
        "phase": phase,
        "disruption_type": (
            scenario["disruption_type"]
            if phase == "disrupted" else "none"
        ),
        "method": method,
        "found": int(found),
        "valid": int(found and not errors),
        "elapsed_ms": round(elapsed_ms, 4),
        "assignments_attempted": result.nodes_explored,
        "preference_penalty": penalty,
        "changed_courses": changes,
        "branches_pruned": (
            result.branches_pruned
            if method == "minimum_disruption_repair" else None
        ),
    }, result.schedule


def run_experiments(
    catalog: dict[str, Course],
    seed: int = SEED,
    per_size: int = 20,
    sizes: tuple[int, ...] = COURSE_SIZES,
    include_impossible: bool = True,
) -> tuple[list[dict], list[dict], list[dict]]:
    """Run all scenarios and return manifest, details, and summary.

    The original timetable is the preference-optimal solution from before
    the disruption. All methods face the same newly disrupted constraints.
    """
    scenarios = generate_scenarios(
        catalog, seed, per_size, sizes, include_impossible
    )
    detail: list[dict] = []
    manifest: list[dict] = []

    for scenario in scenarios:
        requested = scenario["courses"]
        preferences = Preferences(
            avoid_classes_before=scenario["early_threshold"],
            preferred_days_off=tuple(scenario["days_off"]),
            preferred_max_gap_minutes=scenario["max_gap_minutes"],
        )

        initial: dict[str, dict[str, str] | None] = {}

        for method in (
            "backtracking",
            "mrv_forward_checking",
            "preference_generation",
        ):
            row, schedule = _run_method(
                catalog, scenario, preferences, method, "initial",
                None, set(), ()
            )
            detail.append(row)
            initial[method] = schedule

        original = initial["preference_generation"]

        if original is None:
            # No valid original timetable exists to repair.
            continue

        target = scenario["target_course"]
        selected = original[target]
        option = next(
            o for o in catalog[target].options
            if o.option_id == selected
        )

        if scenario["kind"] == "impossible":
            unavailable = {
                o.option_id for o in catalog[target].options
            }
            blocked: tuple[Meeting, ...] = ()
        elif scenario["disruption_type"] == "section_unavailable":
            unavailable = {selected}
            blocked = ()
        else:
            unavailable = set()
            blocked = (option.meetings[0],)

        manifest.append({
            **scenario,
            "original_schedule": original,
            "unavailable_options": sorted(unavailable),
            "blocked_meetings": [
                {
                    "day": meeting.day,
                    "start": meeting.start,
                    "end": meeting.end,
                }
                for meeting in blocked
            ],
        })

        for method in (
            "backtracking",
            "mrv_forward_checking",
            "preference_generation",
            "minimum_disruption_repair",
        ):
            row, _ = _run_method(
                catalog, scenario, preferences, method, "disrupted",
                original, unavailable, blocked
            )
            detail.append(row)

    return manifest, detail, summarize(detail)


def summarize(rows: list[dict]) -> list[dict]:
    """Summarize each size, condition, phase, and method separately."""
    groups: dict[tuple, list[dict]] = defaultdict(list)

    for row in rows:
        key = (
            row["course_count"],
            row["kind"],
            row["phase"],
            row["method"],
        )
        groups[key].append(row)

    def average(values: list[float]) -> float | None:
        return (
            round(statistics.mean(values), 4)
            if values else None
        )

    summary = []

    for key, entries in sorted(groups.items()):
        success = [entry for entry in entries if entry["found"]]
        runtimes = [entry["elapsed_ms"] for entry in entries]

        summary.append(
            dict(
                zip(
                    ("course_count", "kind", "phase", "method"),
                    key
                )
            ) | {
                "instances": len(entries),
                "found": len(success),
                "success_rate_pct": round(
                    100 * len(success) / len(entries), 2
                ),
                "invalid_outputs": sum(
                    bool(e["found"] and not e["valid"])
                    for e in entries
                ),
                "avg_elapsed_ms": average(runtimes),
                "median_elapsed_ms": round(
                    statistics.median(runtimes), 4
                ),
                "avg_assignments": average([
                    e["assignments_attempted"] for e in entries
                ]),
                "avg_penalty": average([
                    e["preference_penalty"] for e in success
                ]),
                "avg_changed_courses": average([
                    e["changed_courses"] for e in success
                    if e["changed_courses"] is not None
                ]),
                "avg_branches_pruned": average([
                    e["branches_pruned"] for e in entries
                    if e["branches_pruned"] is not None
                ]),
            }
        )

    return summary


def save_results(
    output_dir: str | Path,
    manifest: list[dict],
    detail: list[dict],
    summary: list[dict],
    seed: int = SEED,
    per_size: int = 20,
) -> None:
    """Export scenarios, measurements, summaries, and environment data."""
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)

    (destination / "benchmark_scenarios.json").write_text(
        json.dumps({
            "seed": seed,
            "normal_instances_per_size": per_size,
            "scenarios": manifest,
        }, indent=2) + "\n",
        encoding="utf-8",
    )

    metadata = {
        "seed": seed,
        "normal_instances_per_size": per_size,
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "python_version": platform.python_version(),
        "operating_system": platform.system(),
        "operating_system_release": platform.release(),
        "timing_method": "time.perf_counter_ns; milliseconds",
    }

    (destination / "benchmark_environment.json").write_text(
        json.dumps(metadata, indent=2) + "\n",
        encoding="utf-8",
    )

    for filename, headers, rows in (
        ("benchmark_results.csv", RESULT_COLUMNS, detail),
        ("benchmark_summary.csv", SUMMARY_COLUMNS, summary),
    ):
        with (destination / filename).open(
            "w", newline="", encoding="utf-8"
        ) as stream:
            writer = csv.DictWriter(
                stream, fieldnames=headers
            )
            writer.writeheader()
            writer.writerows(rows)
