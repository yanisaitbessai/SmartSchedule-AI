"""Hard-constraint checks used by future scheduling algorithms."""

from collections.abc import Iterable, Mapping, Sequence

from .models import Course, Meeting


def meetings_overlap(a: Meeting, b: Meeting) -> bool:
    """Meeting intervals are half-open: ending at 10:00 allows starting at 10:00."""
    return a.day == b.day and a.start < b.end and b.start < a.end


def validate_schedule(
    catalog: Mapping[str, Course],
    requested_courses: Sequence[str],
    schedule: Mapping[str, str],
    unavailable_options: Iterable[str] = (),
    blocked_meetings: Iterable[Meeting] = (),
) -> list[str]:
    """Return an empty list for a valid schedule, otherwise clear error messages.

    schedule maps each requested course ID to exactly one option ID.
    """
    errors: list[str] = []
    unavailable = set(unavailable_options)
    blocked = tuple(blocked_meetings)
    requested = set(requested_courses)
    selected_meetings: list[tuple[str, Meeting]] = []

    if len(requested) != len(requested_courses):
        errors.append("The requested course list contains duplicates")

    for extra in sorted(set(schedule) - requested):
        errors.append(f"Unexpected course selection: {extra}")

    for course_id in requested_courses:
        course = catalog.get(course_id)
        if course is None:
            errors.append(f"Unknown course: {course_id}")
            continue
        if course_id not in schedule:
            errors.append(f"Missing section selection for {course_id}")
            continue

        option_id = schedule[course_id]
        option = next((o for o in course.options if o.option_id == option_id), None)
        if option is None:
            errors.append(f"Unknown section option {option_id} for {course_id}")
            continue
        if option_id in unavailable:
            errors.append(f"Section option {option_id} is unavailable")

        for meeting in option.meetings:
            if any(meetings_overlap(meeting, block) for block in blocked):
                errors.append(f"Blocked time conflicts with {option_id} on {meeting.day}")
            for other_id, other_meeting in selected_meetings:
                if meetings_overlap(meeting, other_meeting):
                    errors.append(f"Time conflict between {other_id} and {option_id} on {meeting.day}")
            selected_meetings.append((option_id, meeting))

    return errors


def is_schedule_valid(
    catalog: Mapping[str, Course],
    requested_courses: Sequence[str],
    schedule: Mapping[str, str],
    unavailable_options: Iterable[str] = (),
    blocked_meetings: Iterable[Meeting] = (),
) -> bool:
    return not validate_schedule(
        catalog, requested_courses, schedule, unavailable_options, blocked_meetings
    )
