"""Basic chronological backtracking scheduler (Week 2, Step 1)."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from .models import Course, Meeting
from .validation import validate_schedule


@dataclass(frozen=True)
class SearchResult:
    """A valid timetable (if found) and attempted section assignments."""

    schedule: dict[str, str] | None
    nodes_explored: int


def solve_backtracking(
    catalog: Mapping[str, Course],
    requested_courses: Sequence[str],
    unavailable_options: Iterable[str] = (),
    blocked_meetings: Iterable[Meeting] = (),
) -> SearchResult:
    """Find the first valid timetable by trying sections in their listed order.

    This is the baseline search: it does not use MRV, forward checking, or
    preference optimization. A node is counted whenever a section is tried.
    Returns schedule=None when no solution exists.
    """
    requested = list(requested_courses)
    if len(set(requested)) != len(requested):
        raise ValueError("Requested courses contain duplicates")
    for course_id in requested:
        if course_id not in catalog:
            raise ValueError(f"Unknown course: {course_id}")

    unavailable = set(unavailable_options)
    blocked = tuple(blocked_meetings)
    selected: dict[str, str] = {}
    nodes_explored = 0

    def search(index: int) -> dict[str, str] | None:
        nonlocal nodes_explored
        if index == len(requested):
            return selected.copy()

        course_id = requested[index]
        for option in catalog[course_id].options:
            if option.option_id in unavailable:
                continue

            selected[course_id] = option.option_id
            nodes_explored += 1

            # Check only the courses that have been assigned so far.
            if not validate_schedule(
                catalog, requested[:index + 1], selected, unavailable, blocked
            ):
                result = search(index + 1)
                if result is not None:
                    return result
            del selected[course_id]

        return None

    return SearchResult(search(0), nodes_explored)
