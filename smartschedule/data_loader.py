"""Load and verify the fictional course catalog used in experiments."""

import json
from pathlib import Path

from .models import Course, Meeting, SectionOption
from .validation import meetings_overlap


def load_catalog(filepath: str | Path) -> dict[str, Course]:
    with open(filepath, encoding="utf-8") as file:
        raw = json.load(file)

    catalog: dict[str, Course] = {}
    for course_data in raw["courses"]:
        course_id = course_data["course_id"]
        if course_id in catalog:
            raise ValueError(f"Repeated course ID: {course_id}")
        options = []
        option_ids: set[str] = set()
        for data in course_data["options"]:
            option_id = data["option_id"]
            if option_id in option_ids:
                raise ValueError(f"Repeated option ID in {course_id}: {option_id}")
            option_ids.add(option_id)
            meetings = tuple(Meeting.from_dict(item) for item in data["meetings"])
            if not meetings:
                raise ValueError(f"Option {option_id} has no meetings")
            for i in range(len(meetings)):
                for j in range(i + 1, len(meetings)):
                    if meetings_overlap(meetings[i], meetings[j]):
                        raise ValueError(f"Self-conflict in {option_id}")
            options.append(SectionOption(option_id, course_id, meetings))
        if not options:
            raise ValueError(f"Course {course_id} has no available options")
        catalog[course_id] = Course(course_id, course_data["title"], tuple(options))
    return catalog
