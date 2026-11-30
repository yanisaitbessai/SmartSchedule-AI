"""Week 3 demo: search for a valid schedule and a preference-optimized one."""

from pathlib import Path

from smartschedule.backtracking import solve_backtracking
from smartschedule.data_loader import load_catalog
from smartschedule.heuristic_search import solve_mrv_forward_checking
from smartschedule.models import Preferences
from smartschedule.preference_search import solve_preferred_schedule
from smartschedule.preferences import score_schedule
from smartschedule.validation import validate_schedule

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "courses.json"


def main() -> None:
    catalog = load_catalog(CATALOG_PATH)
    total_options = sum(len(course.options) for course in catalog.values())
    print(f"Loaded {len(catalog)} fictional courses and {total_options} section options.")

    requested = list(catalog)[:4]
    unavailable = {"DEMO003-A"}
    preferences = Preferences(
        avoid_classes_before=10 * 60,
        preferred_days_off=("Fri",),
        preferred_max_gap_minutes=60,
    )
    print("\nRequested courses:", ", ".join(requested))
    print("Unavailable section:", ", ".join(sorted(unavailable)))
    print("Preferences: no classes before 10:00, Friday off, gaps <= 60 minutes")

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
            errors = validate_schedule(
                catalog, requested, result.schedule, unavailable_options=unavailable
            )
            score = score_schedule(catalog, requested, result.schedule, preferences)
            print("  Validation errors:", errors)
            print("  Preference penalty:", score.total)
        print("  Section assignments attempted:", result.nodes_explored)

    print("\nNext: add minimum-change branch-and-bound timetable repair.")


if __name__ == "__main__":
    main()
