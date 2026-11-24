"""Backtracking with dynamic MRV and forward checking (Week 2, Step 2)."""

from collections.abc import Iterable, Mapping, Sequence

from .backtracking import SearchResult
from .models import Course, Meeting, SectionOption
from .validation import meetings_overlap, validate_schedule


def options_conflict(first: SectionOption, second: SectionOption) -> bool:
    """Return True when any meetings in two section combinations overlap."""
    return any(
        meetings_overlap(a, b)
        for a in first.meetings
        for b in second.meetings
    )


def solve_mrv_forward_checking(
    catalog: Mapping[str, Course],
    requested_courses: Sequence[str],
    unavailable_options: Iterable[str] = (),
    blocked_meetings: Iterable[Meeting] = (),
) -> SearchResult:
    """Find a valid timetable using MRV and forward checking.

    At each search step, MRV picks the course with the fewest currently
    available section choices. After assigning an option, forward checking
    removes overlapping options from all unassigned courses. As in the
    baseline, nodes_explored counts section assignments attempted.
    """
    requested = list(requested_courses)
    if len(set(requested)) != len(requested):
        raise ValueError("Requested courses contain duplicates")
    for course_id in requested:
        if course_id not in catalog:
            raise ValueError(f"Unknown course: {course_id}")

    unavailable = set(unavailable_options)
    blocked = tuple(blocked_meetings)

    # The domains start with options that are available and do not use
    # a user-blocked time slot. Dictionary insertion order breaks MRV ties.
    domains: dict[str, tuple[SectionOption, ...]] = {}
    for course_id in requested:
        domains[course_id] = tuple(
            option
            for option in catalog[course_id].options
            if option.option_id not in unavailable
            and not any(
                meetings_overlap(meeting, blocked_meeting)
                for meeting in option.meetings
                for blocked_meeting in blocked
            )
        )

    selected: dict[str, str] = {}
    nodes_explored = 0

    def search(remaining: dict[str, tuple[SectionOption, ...]]) -> dict[str, str] | None:
        nonlocal nodes_explored
        if not remaining:
            return selected.copy()
        if any(not options for options in remaining.values()):
            return None

        course_id = min(remaining, key=lambda cid: len(remaining[cid]))
        for option in remaining[course_id]:
            selected[course_id] = option.option_id
            nodes_explored += 1

            # Also checks any internal conflicts within a linked option.
            if validate_schedule(catalog, list(selected), selected, unavailable, blocked):
                del selected[course_id]
                continue

            # Forward checking removes inconsistent choices before trying
            # them as assignments at a deeper level of the search.
            future = {
                other_id: tuple(
                    candidate
                    for candidate in choices
                    if not options_conflict(option, candidate)
                )
                for other_id, choices in remaining.items()
                if other_id != course_id
            }
            if all(future.values()):
                answer = search(future)
                if answer is not None:
                    return answer
            del selected[course_id]

        return None

    return SearchResult(search(domains), nodes_explored)
