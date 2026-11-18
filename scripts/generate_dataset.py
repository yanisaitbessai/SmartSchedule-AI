"""Recreate the fictional 20-course catalog with a fixed random seed."""

import json
import random
from pathlib import Path

SEED = 3106
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri")
TITLES = (
    "Computational Thinking", "Discrete Reasoning", "Introduction to Algorithms",
    "Systems Foundations", "Software Design", "Data Structures",
    "Probability for Computing", "Applied Statistics", "Database Fundamentals",
    "Computer Networks", "Human-Computer Interaction", "Linear Algebra Applications",
    "Artificial Intelligence Concepts", "Operating Systems", "Programming Languages",
    "Information Security", "Web Systems", "Data Analytics",
    "Digital Logic", "Software Quality",
)


def clock(total_minutes: int) -> str:
    return f"{total_minutes // 60:02d}:{total_minutes % 60:02d}"


def make_dataset() -> dict:
    rng = random.Random(SEED)
    courses = []
    for idx, title in enumerate(TITLES, start=1):
        code = f"DEMO{idx:03d}"
        option_count = rng.randint(2, 4)
        options = []
        for option_index in range(option_count):
            day = rng.choice(DAYS)
            begin = rng.choice([9 * 60, 10 * 60 + 30, 12 * 60, 13 * 60 + 30, 15 * 60])
            meetings = [{
                "day": day, "start": clock(begin), "end": clock(begin + 75),
                "component": "lecture",
            }]
            # Some options bundle a second mandatory session (tutorial/lab).
            if idx % 3 == 0:
                extra_day = rng.choice([d for d in DAYS if d != day])
                extra_begin = rng.choice([9 * 60, 11 * 60, 14 * 60, 16 * 60])
                extra_kind = "tutorial" if idx % 2 == 0 else "lab"
                meetings.append({
                    "day": extra_day, "start": clock(extra_begin),
                    "end": clock(extra_begin + 60), "component": extra_kind,
                })
            options.append({
                "option_id": f"{code}-{chr(65 + option_index)}",
                "meetings": meetings,
            })
        courses.append({"course_id": code, "title": title, "options": options})
    return {"description": "Fictional course section combinations; not real university data",
            "seed": SEED, "courses": courses}


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "data" / "courses.json"
    destination.write_text(json.dumps(make_dataset(), indent=2) + "\n", encoding="utf-8")
    print(f"Generated {destination}")
