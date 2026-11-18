"""Week 1 demonstration: load catalog and check hard constraints."""

from pathlib import Path

from smartschedule.data_loader import load_catalog
from smartschedule.models import Meeting
from smartschedule.validation import validate_schedule

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "courses.json"


def main() -> None:
    catalog = load_catalog(CATALOG_PATH)
    total_options = sum(len(course.options) for course in catalog.values())
    print(f"Loaded {len(catalog)} fictional courses and {total_options} section options.")
    course = next(iter(catalog.values()))
    option = course.options[0]
    schedule = {course.course_id: option.option_id}
    print(f"\nExample selection: {course.course_id} -> {option.option_id}")
    print("Validation errors:", validate_schedule(catalog, [course.course_id], schedule))

    meeting = option.meetings[0]
    block = Meeting(meeting.day, meeting.start, meeting.end, "blocked")
    errors = validate_schedule(catalog, [course.course_id], schedule,
                               blocked_meetings=[block])
    print("\nAfter blocking the selected meeting:")
    for error in errors:
        print("-", error)
    print("\nNext milestone: implement backtracking and MRV/forward checking.")


if __name__ == "__main__":
    main()
