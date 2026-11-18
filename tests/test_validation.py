"""Unit tests for Week 1 scheduling constraints."""

import unittest
from pathlib import Path

from smartschedule.data_loader import load_catalog
from smartschedule.models import Course, Meeting, SectionOption, minutes
from smartschedule.validation import meetings_overlap, validate_schedule


class ValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        m = Meeting
        self.catalog = {
            "A": Course("A", "Sample A", (
                SectionOption("A-1", "A", (m("Mon", 540, 600),)),
                SectionOption("A-2", "A", (m("Tue", 540, 600),)),
            )),
            "B": Course("B", "Sample B", (
                SectionOption("B-1", "B", (m("Mon", 570, 630),)),
                SectionOption("B-2", "B", (m("Mon", 600, 660),)),
            )),
        }

    def test_time_parser(self):
        self.assertEqual(minutes("09:30"), 570)

    def test_invalid_time_format(self):
        with self.assertRaises(ValueError):
            minutes("9:30")

    def test_same_day_overlap(self):
        self.assertTrue(meetings_overlap(Meeting("Mon", 540, 600),
                                         Meeting("Mon", 570, 630)))

    def test_adjacent_meetings_are_not_overlapping(self):
        self.assertFalse(meetings_overlap(Meeting("Mon", 540, 600),
                                          Meeting("Mon", 600, 660)))

    def test_different_days_do_not_overlap(self):
        self.assertFalse(meetings_overlap(Meeting("Mon", 540, 600),
                                          Meeting("Tue", 540, 600)))

    def test_one_course_valid(self):
        self.assertEqual(validate_schedule(self.catalog, ["A"], {"A": "A-1"}), [])

    def test_two_courses_valid(self):
        self.assertEqual(validate_schedule(self.catalog, ["A", "B"],
                                           {"A": "A-1", "B": "B-2"}), [])

    def test_overlapping_courses_rejected(self):
        errors = validate_schedule(self.catalog, ["A", "B"],
                                   {"A": "A-1", "B": "B-1"})
        self.assertTrue(any("Time conflict" in e for e in errors))

    def test_missing_selection_rejected(self):
        errors = validate_schedule(self.catalog, ["A", "B"], {"A": "A-1"})
        self.assertTrue(any("Missing" in e for e in errors))

    def test_unknown_course_rejected(self):
        errors = validate_schedule(self.catalog, ["UNKNOWN"], {})
        self.assertTrue(any("Unknown course" in e for e in errors))

    def test_unknown_option_rejected(self):
        errors = validate_schedule(self.catalog, ["A"], {"A": "NOT-AN-OPTION"})
        self.assertTrue(any("Unknown section option" in e for e in errors))

    def test_unavailable_option_rejected(self):
        errors = validate_schedule(self.catalog, ["A"], {"A": "A-1"},
                                   unavailable_options={"A-1"})
        self.assertTrue(any("unavailable" in e for e in errors))

    def test_blocked_time_rejected(self):
        errors = validate_schedule(self.catalog, ["A"], {"A": "A-1"},
                                   blocked_meetings=[Meeting("Mon", 555, 565)])
        self.assertTrue(any("Blocked time" in e for e in errors))

    def test_unexpected_selection_rejected(self):
        errors = validate_schedule(self.catalog, ["A"],
                                   {"A": "A-1", "B": "B-2"})
        self.assertTrue(any("Unexpected" in e for e in errors))

    def test_duplicate_requests_rejected(self):
        errors = validate_schedule(self.catalog, ["A", "A"], {"A": "A-1"})
        self.assertTrue(any("duplicates" in e for e in errors))

    def test_generated_catalog_has_20_courses(self):
        path = Path(__file__).resolve().parents[1] / "data" / "courses.json"
        catalog = load_catalog(path)
        self.assertEqual(len(catalog), 20)
        self.assertTrue(all(2 <= len(course.options) <= 4 for course in catalog.values()))


if __name__ == "__main__":
    unittest.main()
