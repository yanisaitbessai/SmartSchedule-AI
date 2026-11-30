"""Find a lowest-penalty timetable with MRV and forward checking."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from .heuristic_search import options_conflict
from .models import Course, Meeting, Preferences, SectionOption
from .preferences import PreferenceScore, PreferenceWeights, score_schedule
from .validation import meetings_overlap, validate_schedule


@dataclass(frozen=True)
class PreferredSearchResult:
    """Best timetable found, its preference score, and attempted assignments."""

    schedule: dict[str, str] | None
    score: PreferenceScore | None
    nodes_explored: int


def solve_preferred_schedule(
    catalog: Mapping[str, Course],
    requested_courses: Sequence[str],
    preferences: Preferences = Preferences(),
    unavailable_options: Iterable[str] = (),
    blocked_meetings: Iterable[Meeting] = (),
    weights: PreferenceWeights = PreferenceWeights(),
) -> PreferredSearchResult:
    """Enumerate feasible schedules and return one with minimum weighted cost.

    MRV and forward checking reduce conflicts, but the search visits every
    feasible complete assignment to guarantee an optimum. Ties retain the
    first solution encountered. This is an exact small-instance baseline;
    Week 3 repair will add branch-and-bound for a different objective.
    """
    requested = list(requested_courses)
    if len(set(requested)) != len(requested):
        raise ValueError("Requested courses contain duplicates")
    for course_id in requested:
        if course_id not in catalog:
            raise ValueError(f"Unknown course: {course_id}")

    # Also validates the preference settings when the instance is infeasible.
    score_schedule(catalog, [], {}, preferences, weights)

    unavailable = set(unavailable_options)
    blocked = tuple(blocked_meetings)
    domains: dict[str, tuple[SectionOption, ...]] = {
        course_id: tuple(
            option for option in catalog[course_id].options
            if option.option_id not in unavailable
            and not any(
                meetings_overlap(meeting, block)
                for meeting in option.meetings
                for block in blocked
            )
        )
        for course_id in requested
    }
    selected: dict[str, str] = {}
    best_schedule: dict[str, str] | None = None
    best_score: PreferenceScore | None = None
    nodes_explored = 0

    def search(remaining: dict[str, tuple[SectionOption, ...]]) -> None:
        nonlocal best_schedule, best_score, nodes_explored
        if not remaining:
            candidate = score_schedule(catalog, requested, selected, preferences, weights)
            if best_score is None or candidate.total < best_score.total:
                best_schedule = selected.copy()
                best_score = candidate
            return
        if any(not options for options in remaining.values()):
            return

        course_id = min(remaining, key=lambda cid: len(remaining[cid]))
        for option in remaining[course_id]:
            selected[course_id] = option.option_id
            nodes_explored += 1
            if not validate_schedule(catalog, list(selected), selected, unavailable, blocked):
                future = {
                    other_id: tuple(
                        candidate for candidate in choices
                        if not options_conflict(option, candidate)
                    )
                    for other_id, choices in remaining.items()
                    if other_id != course_id
                }
                if all(future.values()):
                    search(future)
            del selected[course_id]

    search(domains)
    return PreferredSearchResult(best_schedule, best_score, nodes_explored)
