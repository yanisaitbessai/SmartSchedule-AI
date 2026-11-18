"""Data structures for course meetings, course sections, and preferences."""

from dataclasses import dataclass

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri")


def minutes(time_text: str) -> int:
    """Convert a 24-hour HH:MM time to minutes after midnight."""
    parts = time_text.split(":")
    if len(parts) != 2 or len(parts[0]) != 2 or len(parts[1]) != 2:
        raise ValueError(f"Invalid time format: {time_text!r}")
    if not all(part.isdigit() for part in parts):
        raise ValueError(f"Invalid time format: {time_text!r}")
    hour, minute = map(int, parts)
    if not (0 <= hour < 24 and 0 <= minute < 60):
        raise ValueError(f"Invalid time: {time_text!r}")
    return hour * 60 + minute


@dataclass(frozen=True)
class Meeting:
    day: str
    start: int
    end: int
    component: str = "lecture"

    def __post_init__(self) -> None:
        if self.day not in DAYS:
            raise ValueError(f"Unsupported day: {self.day}")
        if not (0 <= self.start < self.end <= 24 * 60):
            raise ValueError("Meeting must have a valid, positive duration")

    @classmethod
    def from_dict(cls, item: dict) -> "Meeting":
        return cls(
            day=item["day"],
            start=minutes(item["start"]),
            end=minutes(item["end"]),
            component=item.get("component", "lecture"),
        )


@dataclass(frozen=True)
class SectionOption:
    """An indivisible lecture/tutorial/lab combination for one course."""

    option_id: str
    course_id: str
    meetings: tuple[Meeting, ...]


@dataclass(frozen=True)
class Course:
    course_id: str
    title: str
    options: tuple[SectionOption, ...]


@dataclass(frozen=True)
class Preferences:
    """Soft preferences, to be scored in the later optimization milestone."""

    avoid_classes_before: int = 10 * 60
    preferred_days_off: tuple[str, ...] = ()
    preferred_max_gap_minutes: int = 60
