"""Week 2 demo: compare chronological backtracking with MRV/forward checking."""

from pathlib import Path

from smartschedule.backtracking import solve_backtracking
from smartschedule.data_loader import load_catalog
from smartschedule.heuristic_search import solve_mrv_forward_checking
from smartschedule.validation import validate_schedule

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "courses.json"


def main() -> None:
    catalog = load_catalog(CATALOG_PATH)
    total_options = sum(len(course.options) for course in catalog.values())
    print(f"Loaded {len(catalog)} fictional courses and {total_options} section options.")

    requested = list(catalog)[:4]
    unavailable = {"DEMO003-A"}
    print("\nRequested courses:", ", ".join(requested))
    print("Unavailable section:", ", ".join(sorted(unavailable)))

    for name, solver in (
        ("Basic backtracking", solve_backtracking),
        ("MRV + forward checking", solve_mrv_forward_checking),
    ):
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
            print("  Validation errors:", errors)
        print("  Section assignments attempted:", result.nodes_explored)

    print("\nNext milestone: preference scoring and minimum-change timetable repair.")


if __name__ == "__main__":
    main()
