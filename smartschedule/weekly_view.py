"""Display-ready weekday meetings, independent of the Tkinter interface."""

from collections.abc import Mapping
from dataclasses import dataclass

from .models import DAYS, Course, Meeting, minutes
from .validation import validate_schedule


@dataclass(frozen=True)
class TimetableBlock:
    """One scheduled lecture, tutorial, or lab on the weekly grid."""

    course_id: str
    option_id: str
    day: str
    start: int
    end: int
    component: str
    changed: bool


def format_time(value: int) -> str:
    """Render an integer minute offset as a 24-hour clock time."""
    if not 0 <= value <= 24 * 60:
        raise ValueError("Time must be within a day")
    return f"{value // 60:02d}:{value % 60:02d}"


def create_time_block(day: str, start: str, end: str) -> Meeting:
    """Create a blocked interval from UI selections; reject invalid ranges."""
    return Meeting(day, minutes(start), minutes(end), "blocked")


def build_timetable_blocks(
    catalog: Mapping[str, Course],
    schedule: Mapping[str, str],
    original_schedule: Mapping[str, str] | None = None,
) -> list[TimetableBlock]:
    """Expand linked course options into individual meetings sorted for display.

    A course is marked changed if its section differs from the original.
    The GUI uses this flag to highlight every meeting of that course.
    """
    errors = validate_schedule(catalog, list(schedule), schedule)
    if errors:
        raise ValueError("Invalid timetable: " + "; ".join(errors))

    result: list[TimetableBlock] = []
    for course_id, option_id in schedule.items():
        option = next(
            option for option in catalog[course_id].options
            if option.option_id == option_id
        )
        changed = (
            original_schedule is not None
            and original_schedule.get(course_id) != option_id
        )
        for meeting in option.meetings:
            result.append(TimetableBlock(
                course_id, option_id, meeting.day, meeting.start,
                meeting.end, meeting.component, changed,
            ))
    return sorted(
        result,
        key=lambda block: (DAYS.index(block.day), block.start, block.course_id, block.end),
    )
