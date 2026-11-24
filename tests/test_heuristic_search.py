"""Tests for MRV, forward checking, and comparisons with baseline search."""

import unittest
from pathlib import Path

from smartschedule.backtracking import solve_backtracking
from smartschedule.data_loader import load_catalog
from smartschedule.heuristic_search import solve_mrv_forward_checking
from smartschedule.models import Course, Meeting, SectionOption
from smartschedule.validation import validate_schedule


class HeuristicSearchTests(unittest.TestCase):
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

    def test_generates_valid_timetable(self):
        result = solve_mrv_forward_checking(self.catalog, ["A", "B"])
        self.assertIsNotNone(result.schedule)
        self.assertEqual(validate_schedule(self.catalog, ["A", "B"], result.schedule), [])

    def test_mrv_selects_course_with_fewer_options_first(self):
        m = Meeting
        catalog = {
            "A": Course("A", "Many options", (
                SectionOption("A-1", "A", (m("Mon", 540, 600),)),
                SectionOption("A-2", "A", (m("Tue", 540, 600),)),
                SectionOption("A-3", "A", (m("Wed", 540, 600),)),
            )),
            "B": Course("B", "One option", (
                SectionOption("B-1", "B", (m("Mon", 540, 600),)),
            )),
        }
        baseline = solve_backtracking(catalog, ["A", "B"])
        improved = solve_mrv_forward_checking(catalog, ["A", "B"])
        self.assertEqual(improved.schedule, {"B": "B-1", "A": "A-2"})
        self.assertLess(improved.nodes_explored, baseline.nodes_explored)

    def test_forward_checking_catches_impossible_branch_early(self):
        m = Meeting
        catalog = {
            "A": Course("A", "A", (
                SectionOption("A-1", "A", (m("Mon", 540, 600),)),
            )),
            "B": Course("B", "B", (
                SectionOption("B-1", "B", (m("Mon", 550, 610),)),
            )),
        }
        baseline = solve_backtracking(catalog, ["A", "B"])
        improved = solve_mrv_forward_checking(catalog, ["A", "B"])
        self.assertIsNone(improved.schedule)
        self.assertLess(improved.nodes_explored, baseline.nodes_explored)

    def test_respects_unavailable_options(self):
        result = solve_mrv_forward_checking(self.catalog, ["A", "B"], {"A-1"})
        self.assertEqual(result.schedule, {"A": "A-2", "B": "B-1"})

    def test_respects_blocked_times(self):
        blocked = [Meeting("Mon", 540, 600, "blocked")]
        result = solve_mrv_forward_checking(
            self.catalog, ["A", "B"], blocked_meetings=blocked
        )
        self.assertEqual(
            validate_schedule(
                self.catalog, ["A", "B"], result.schedule, blocked_meetings=blocked
            ), []
        )
        self.assertEqual(result.schedule, {"A": "A-2", "B": "B-2"})

    def test_reports_no_solution_when_all_options_are_unavailable(self):
        result = solve_mrv_forward_checking(
            self.catalog, ["A"], unavailable_options={"A-1", "A-2"}
        )
        self.assertIsNone(result.schedule)
        self.assertEqual(result.nodes_explored, 0)

    def test_reports_no_solution_for_conflicting_courses(self):
        result = solve_mrv_forward_checking(
            self.catalog, ["A", "B"], unavailable_options={"A-2", "B-2"}
        )
        self.assertIsNone(result.schedule)

    def test_empty_request(self):
        result = solve_mrv_forward_checking(self.catalog, [])
        self.assertEqual(result.schedule, {})
        self.assertEqual(result.nodes_explored, 0)

    def test_unknown_course_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown course"):
            solve_mrv_forward_checking(self.catalog, ["NOT-HERE"])

    def test_duplicate_course_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            solve_mrv_forward_checking(self.catalog, ["A", "A"])

    def test_linked_lab_conflicts_are_checked(self):
        m = Meeting
        linked = Course("C", "Linked course", (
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
        result = solve_mrv_forward_checking(catalog, ["A", "C"])
        self.assertIsNotNone(result.schedule)
        self.assertEqual(validate_schedule(catalog, ["A", "C"], result.schedule), [])

    def test_real_catalog_four_courses_matches_hard_constraints(self):
        filepath = Path(__file__).resolve().parents[1] / "data" / "courses.json"
        catalog = load_catalog(filepath)
        requested = list(catalog)[:4]
        result = solve_mrv_forward_checking(catalog, requested, {"DEMO003-A"})
        self.assertIsNotNone(result.schedule)
        self.assertEqual(
            validate_schedule(
                catalog, requested, result.schedule, unavailable_options={"DEMO003-A"}
            ), []
        )


if __name__ == "__main__":
    unittest.main()
