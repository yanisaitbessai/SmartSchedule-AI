"""Week 3 demo: generation, preferences, and minimum-disruption repair."""

from pathlib import Path

from smartschedule.backtracking import solve_backtracking
from smartschedule.data_loader import load_catalog
from smartschedule.heuristic_search import solve_mrv_forward_checking
from smartschedule.models import Preferences
from smartschedule.preference_search import solve_preferred_schedule
from smartschedule.preferences import score_schedule
from smartschedule.repair import count_changed_sections, repair_timetable
from smartschedule.validation import validate_schedule

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "courses.json"


def main() -> None:
    catalog = load_catalog(CATALOG_PATH)
    total_options = sum(len(course.options) for course in catalog.values())
    requested = list(catalog)[:4]
    preferences = Preferences(
        avoid_classes_before=10 * 60,
        preferred_days_off=("Fri",),
        preferred_max_gap_minutes=60,
    )
    print(f"Loaded {len(catalog)} fictional courses and {total_options} section options.")
    print("\nRequested courses:", ", ".join(requested))
    print("Preferences: no classes before 10:00, Friday off, gaps <= 60 minutes")

    # Keep the earlier Week 2 and Week 3 generation demonstration.
    unavailable = {"DEMO003-A"}
    print("\nGeneration example — unavailable option:", ", ".join(sorted(unavailable)))
    for name, solver in (
        ("Basic backtracking", solve_backtracking),
        ("MRV + forward checking", solve_mrv_forward_checking),
        ("Preference-optimized generation", solve_preferred_schedule),
    ):
        if name == "Preference-optimized generation":
            result = solver(
                catalog, requested, preferences, unavailable_options=unavailable
            )
        else:
            result = solver(catalog, requested, unavailable_options=unavailable)

        print(f"\n{name}:")
        if result.schedule is None:
            print("  No conflict-free timetable exists.")
        else:
            for course_id in requested:
                print(f"  {course_id} -> {result.schedule[course_id]}")
            print("  Validation errors:", validate_schedule(
                catalog, requested, result.schedule, unavailable
            ))
            print("  Preference penalty:", score_schedule(
                catalog, requested, result.schedule, preferences
            ).total)
        print("  Section assignments attempted:", result.nodes_explored)

    # Start from a valid schedule, then introduce an actual disruption.
    original_result = solve_preferred_schedule(catalog, requested, preferences)
    if original_result.schedule is None:
        print("\nNo initial timetable exists to repair.")
        return
    original = original_result.schedule
    removed = original["DEMO002"]
    disruption = {removed}

    repaired = repair_timetable(
        catalog, requested, original, preferences,
        unavailable_options=disruption,
    )
    regenerated = solve_preferred_schedule(
        catalog, requested, preferences,
        unavailable_options=disruption,
    )

    print("\n--- Minimum-disruption repair versus regeneration ---")
    print("Original timetable:")
    for course_id in requested:
        print(f"  {course_id} -> {original[course_id]}")
    print("Newly unavailable section:", removed)

    for name, result in (
        ("Minimum-disruption repair", repaired),
        ("Regeneration (no stability objective)", regenerated),
    ):
        print(f"\n{name}:")
        if result.schedule is None:
            print("  No valid timetable exists after disruption.")
            continue
        for course_id in requested:
            print(f"  {course_id} -> {result.schedule[course_id]}")
        print("  Validation errors:", validate_schedule(
            catalog, requested, result.schedule, disruption
        ))
        print("  Changed course selections:", count_changed_sections(
            requested, original, result.schedule
        ))
        print("  Preference penalty:", result.score.total)
        print("  Section assignments attempted:", result.nodes_explored)
        if name == "Minimum-disruption repair":
            print("  Branches pruned by bounds:", result.branches_pruned)

    print("\nNext: interactive timetable view and reproducible benchmarks.")


if __name__ == "__main__":
    main()
