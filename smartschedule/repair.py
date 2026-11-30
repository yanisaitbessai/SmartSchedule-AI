"""Minimum-disruption timetable repair using branch-and-bound search."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from .heuristic_search import options_conflict
from .models import Course, Meeting, Preferences, SectionOption
from .preferences import PreferenceScore, PreferenceWeights, score_schedule
from .validation import meetings_overlap, validate_schedule


@dataclass(frozen=True)
class RepairResult:
    """Best repair and diagnostics; lower changed_courses is the first priority."""

    schedule: dict[str, str] | None
    changed_courses: int | None
    score: PreferenceScore | None
    nodes_explored: int
    branches_pruned: int


def count_changed_sections(
    requested_courses: Sequence[str],
    original_schedule: Mapping[str, str],
    new_schedule: Mapping[str, str],
) -> int:
    """Count courses whose selected section combination changed."""
    return sum(
        original_schedule[course_id] != new_schedule[course_id]
        for course_id in requested_courses
    )


def repair_timetable(
    catalog: Mapping[str, Course],
    requested_courses: Sequence[str],
    original_schedule: Mapping[str, str],
    preferences: Preferences = Preferences(),
    unavailable_options: Iterable[str] = (),
    blocked_meetings: Iterable[Meeting] = (),
    weights: PreferenceWeights = PreferenceWeights(),
) -> RepairResult:
    """Repair a previously valid timetable after a new disruption.

    Objective is lexicographic: minimize changed course selections first,
    then the weighted preference penalty among equally small repairs.
    MRV and forward checking reject conflicts. Branch-and-bound prunes
    partial assignments that cannot improve the incumbent solution.

    nodes_explored counts attempted section assignments, matching the
    project's other solvers; branches_pruned counts bound-based cutoffs.
    """
    requested = list(requested_courses)
    if len(requested) != len(set(requested)):
        raise ValueError("Requested courses contain duplicates")
    for course_id in requested:
        if course_id not in catalog:
            raise ValueError(f"Unknown course: {course_id}")

    # The old timetable must be valid before the newly introduced disruption.
    # It may (and often will) violate the newly blocked/unavailable choices.
    errors = validate_schedule(catalog, requested, original_schedule)
    if errors:
        raise ValueError("Original timetable is invalid: " + "; ".join(errors))

    # Validate preferences even if the new problem proves infeasible.
    score_schedule(catalog, [], {}, preferences, weights)

    unavailable = set(unavailable_options)
    blocked = tuple(blocked_meetings)
    domains: dict[str, tuple[SectionOption, ...]] = {}
    for course_id in requested:
        choices = tuple(
            option
            for option in catalog[course_id].options
            if option.option_id not in unavailable
            and not any(
                meetings_overlap(meeting, block)
                for meeting in option.meetings
                for block in blocked
            )
        )
        # Try keeping each old selection first to find good bounds quickly.
        domains[course_id] = tuple(
            sorted(
                choices,
                key=lambda option: option.option_id != original_schedule[course_id],
            )
        )

    selected: dict[str, str] = {}
    best_schedule: dict[str, str] | None = None
    best_score: PreferenceScore | None = None
    best_changes: int | None = None
    nodes_explored = 0
    branches_pruned = 0

    def unavoidable_changes(remaining: Mapping[str, tuple[SectionOption, ...]]) -> int:
        """Admissible lower bound: courses whose original option has vanished."""
        return sum(
            all(option.option_id != original_schedule[course_id] for option in choices)
            for course_id, choices in remaining.items()
        )

    def preference_lower_bound() -> int:
        """Nonnegative early/free-day penalties already forced by selections.

        Future meetings cannot remove existing early starts or restore a
        preferred day once occupied. Gaps are deliberately excluded because
        future meetings might fill them and lower their penalty.
        """
        early = 0
        occupied_days: set[str] = set()
        for course_id, option_id in selected.items():
            option = next(
                opt for opt in catalog[course_id].options
                if opt.option_id == option_id
            )
            for meeting in option.meetings:
                early += max(0, preferences.avoid_classes_before - meeting.start)
                occupied_days.add(meeting.day)
        missed_days = sum(
            day in occupied_days for day in preferences.preferred_days_off
        )
        return weights.early * early + weights.days_off * missed_days

    def search(
        remaining: dict[str, tuple[SectionOption, ...]],
        changes_so_far: int,
    ) -> None:
        nonlocal best_schedule, best_score, best_changes
        nonlocal nodes_explored, branches_pruned

        if any(not choices for choices in remaining.values()):
            return

        minimum_changes = changes_so_far + unavoidable_changes(remaining)
        if best_changes is not None:
            if minimum_changes > best_changes:
                branches_pruned += 1
                return
            if (
                minimum_changes == best_changes
                and best_score is not None
                and preference_lower_bound() >= best_score.total
            ):
                branches_pruned += 1
                return

        if not remaining:
            candidate_score = score_schedule(
                catalog, requested, selected, preferences, weights
            )
            if (
                best_changes is None
                or changes_so_far < best_changes
                or (
                    changes_so_far == best_changes
                    and best_score is not None
                    and candidate_score.total < best_score.total
                )
            ):
                best_schedule = selected.copy()
                best_score = candidate_score
                best_changes = changes_so_far
            return

        course_id = min(remaining, key=lambda cid: len(remaining[cid]))
        for option in remaining[course_id]:
            selected[course_id] = option.option_id
            nodes_explored += 1

            if not validate_schedule(
                catalog, list(selected), selected, unavailable, blocked
            ):
                future = {
                    other_id: tuple(
                        choice for choice in choices
                        if not options_conflict(option, choice)
                    )
                    for other_id, choices in remaining.items()
                    if other_id != course_id
                }
                if all(future.values()):
                    search(
                        future,
                        changes_so_far
                        + (option.option_id != original_schedule[course_id]),
                    )
            del selected[course_id]

    search(domains, 0)
    return RepairResult(
        best_schedule, best_changes, best_score, nodes_explored, branches_pruned
    )
