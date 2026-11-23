"""Tests for the baseline backtracking scheduler (Week 2, Step 1)."""

import unittest
from pathlib import Path

from smartschedule.backtracking import solve_backtracking
from smartschedule.data_loader import load_catalog
from smartschedule.models import Course, Meeting, SectionOption
from smartschedule.validation import validate_schedule


class BacktrackingTests(unittest.TestCase):
    def setUp(self) -> None:
        m = Meeting
        self.catalog = {
            "A": Course("A", "Course A", (
                SectionOption("A-1", "A", (m("Mon", 540, 600),)),
                SectionOption("A-2", "A", (m("Tue", 540, 600),)),
            )),
            "B": Course("B", "Course B", (
                SectionOption("B-1", "B", (m("Mon", 570, 630),)),
                SectionOption("B-2", "B", (m("Mon", 600, 660),)),
            )),
        }

    def test_finds_valid_schedule_after_skipping_conflict(self):
        result = solve_backtracking(self.catalog, ["A", "B"])
        self.assertEqual(result.schedule, {"A": "A-1", "B": "B-2"})
        self.assertEqual(result.nodes_explored, 3)
        self.assertEqual(
            validate_schedule(self.catalog, ["A", "B"], result.schedule),
            []
        )

    def test_respects_unavailable_sections(self):
        result = solve_backtracking(
            self.catalog, ["A", "B"], {"A-1"}
        )
        self.assertEqual(result.schedule, {"A": "A-2", "B": "B-1"})

    def test_respects_blocked_meeting_times(self):
        block = Meeting("Mon", 540, 600, "blocked")
        result = solve_backtracking(
            self.catalog, ["A", "B"], blocked_meetings=[block]
        )
        self.assertEqual(result.schedule, {"A": "A-2", "B": "B-2"})

    def test_reports_no_solution_when_all_choices_conflict(self):
        result = solve_backtracking(
            self.catalog,
            ["A", "B"],
            unavailable_options={"A-2", "B-2"}
        )
        self.assertIsNone(result.schedule)
        self.assertGreater(result.nodes_explored, 0)

    def test_empty_course_request_is_valid(self):
        result = solve_backtracking(self.catalog, [])
        self.assertEqual(result.schedule, {})
        self.assertEqual(result.nodes_explored, 0)

    def test_unknown_course_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown course"):
            solve_backtracking(self.catalog, ["UNKNOWN"])

    def test_duplicate_course_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            solve_backtracking(self.catalog, ["A", "A"])

    def test_linked_lab_conflicts_are_checked(self):
        m = Meeting
        linked = Course("C", "Course C", (
            SectionOption("C-1", "C", (
                m("Wed", 540, 600, "lecture"),
                m("Mon", 570, 630, "lab"),
            )),
            SectionOption("C-2", "C", (
                m("Wed", 540, 600, "lecture"),
                m("Thu", 570, 630, "lab"),
            )),
        ))
        catalog = {**self.catalog, "C": linked}
        result = solve_backtracking(catalog, ["A", "C"])
        self.assertEqual(result.schedule, {"A": "A-1", "C": "C-2"})

    def test_generated_dataset_four_courses(self):
        path = Path(__file__).resolve().parents[1] / "data" / "courses.json"
        catalog = load_catalog(path)
        requested = list(catalog)[:4]
        result = solve_backtracking(catalog, requested)
        self.assertIsNotNone(result.schedule)
        self.assertEqual(
            validate_schedule(catalog, requested, result.schedule),
            []
        )


if __name__ == "__main__":
    unittest.main()
