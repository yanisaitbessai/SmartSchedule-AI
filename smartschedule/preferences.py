"""Weighted soft preferences for valid weekly timetables."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .models import DAYS, Course, Preferences
from .validation import validate_schedule


@dataclass(frozen=True)
class PreferenceWeights:
    """Penalty points per early minute, excess gap minute, and lost free day."""

    early: int = 1
    gaps: int = 1
    days_off: int = 180

    def __post_init__(self) -> None:
        if min(self.early, self.gaps, self.days_off) < 0:
            raise ValueError("Preference weights cannot be negative")


@dataclass(frozen=True)
class PreferenceScore:
    """Raw preference violations and their weighted total (lower is better)."""

    early_minutes: int
    excess_gap_minutes: int
    missed_days_off: int
    total: int


def score_schedule(
    catalog: Mapping[str, Course],
    requested_courses: Sequence[str],
    schedule: Mapping[str, str],
    preferences: Preferences = Preferences(),
    weights: PreferenceWeights = PreferenceWeights(),
) -> PreferenceScore:
    """Score a complete, conflict-free timetable; lower totals are preferable.

    Early penalty: minutes before the preferred threshold at each meeting start.
    Gap penalty: minutes beyond the preferred maximum between consecutive
    meetings on the same day. Free-day penalty: one violation per preferred
    day off that contains at least one class.
    """
    if not 0 <= preferences.avoid_classes_before <= 24 * 60:
        raise ValueError("Early-class threshold must be within a day")
    if preferences.preferred_max_gap_minutes < 0:
        raise ValueError("Maximum preferred gap cannot be negative")
    if len(set(preferences.preferred_days_off)) != len(preferences.preferred_days_off):
        raise ValueError("Preferred days off contain duplicates")
    if any(day not in DAYS for day in preferences.preferred_days_off):
        raise ValueError("Preferred days off must be weekdays")

    errors = validate_schedule(catalog, requested_courses, schedule)
    if errors:
        raise ValueError("Cannot score invalid timetable: " + "; ".join(errors))

    meetings_by_day: dict[str, list] = {day: [] for day in DAYS}
    for course_id in requested_courses:
        option_id = schedule[course_id]
        option = next(
            option for option in catalog[course_id].options
            if option.option_id == option_id
        )
        for meeting in option.meetings:
            meetings_by_day[meeting.day].append(meeting)

    early_minutes = 0
    excess_gap_minutes = 0
    for day_meetings in meetings_by_day.values():
        day_meetings.sort(key=lambda meeting: meeting.start)
        early_minutes += sum(
            max(0, preferences.avoid_classes_before - meeting.start)
            for meeting in day_meetings
        )
        excess_gap_minutes += sum(
            max(0, next_meeting.start - previous.end
                - preferences.preferred_max_gap_minutes)
            for previous, next_meeting in zip(day_meetings, day_meetings[1:])
        )

    missed_days_off = sum(
        bool(meetings_by_day[day]) for day in preferences.preferred_days_off
    )
    total = (
        weights.early * early_minutes
        + weights.gaps * excess_gap_minutes
        + weights.days_off * missed_days_off
    )
    return PreferenceScore(early_minutes, excess_gap_minutes, missed_days_off, total)
