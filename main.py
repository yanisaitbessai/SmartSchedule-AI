"""Week 2 demonstration: find a valid timetable with basic backtracking."""

from pathlib import Path

from smartschedule.backtracking import solve_backtracking
from smartschedule.data_loader import load_catalog
from smartschedule.validation import validate_schedule

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "courses.json"


def main() -> None:
    catalog = load_catalog(CATALOG_PATH)
    total_options = sum(len(course.options) for course in catalog.values())
    print(f"Loaded {len(catalog)} fictional courses and {total_options} section options.")

    requested = list(catalog)[:4]
    unavailable = {"DEMO003-A"}  # Makes the search explore other combinations.
    result = solve_backtracking(catalog, requested, unavailable_options=unavailable)
    print("\nRequested courses:", ", ".join(requested))
    print("Unavailable section:", ", ".join(sorted(unavailable)))

    if result.schedule is None:
        print("No conflict-free timetable exists for these courses.")
    else:
        print("Generated timetable:")
        for course_id, option_id in result.schedule.items():
            print(f"  {course_id} -> {option_id}")
        errors = validate_schedule(
            catalog, requested, result.schedule, unavailable_options=unavailable
        )
        print("Validation errors:", errors)

    print("Section assignments attempted:", result.nodes_explored)
    print("\nNext: add MRV and forward checking to improve search efficiency.")


if __name__ == "__main__":
    main()
