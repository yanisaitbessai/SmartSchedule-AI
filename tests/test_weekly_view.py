"""Headless tests for the interactive timetable's display data."""

import unittest
from pathlib import Path

from smartschedule.data_loader import load_catalog
from smartschedule.models import Course, Meeting, SectionOption
from smartschedule.weekly_view import (
    build_timetable_blocks, create_time_block, format_time,
)


class WeeklyViewTests(unittest.TestCase):
    def setUp(self) -> None:
        m = Meeting
        self.catalog = {
            "A": Course("A", "Course A", (
                SectionOption("A-old", "A", (
                    m("Mon", 540, 600, "lecture"),
                    m("Wed", 660, 720, "lab"),
                )),
                SectionOption("A-new", "A", (
                    m("Tue", 600, 660, "lecture"),
                    m("Thu", 660, 720, "lab"),
                )),
            )),
            "B": Course("B", "Course B", (
                SectionOption("B-1", "B", (m("Fri", 780, 840),)),
            )),
        }

    def test_expands_linked_lecture_and_lab(self):
        blocks = build_timetable_blocks(self.catalog, {"A": "A-old"})
        self.assertEqual(len(blocks), 2)
        self.assertEqual({block.component for block in blocks}, {"lecture", "lab"})

    def test_correct_day_and_times(self):
        blocks = build_timetable_blocks(self.catalog, {"A": "A-old"})
        self.assertEqual((blocks[0].day, blocks[0].start, blocks[0].end),
                         ("Mon", 540, 600))

    def test_blocks_sorted_by_weekday(self):
        blocks = build_timetable_blocks(
            self.catalog, {"B": "B-1", "A": "A-old"}
        )
        self.assertEqual([block.day for block in blocks], ["Mon", "Wed", "Fri"])

    def test_changed_course_highlights_all_components(self):
        blocks = build_timetable_blocks(
            self.catalog, {"A": "A-new"}, {"A": "A-old"}
        )
        self.assertEqual(len(blocks), 2)
        self.assertTrue(all(block.changed for block in blocks))

    def test_unchanged_course_not_highlighted(self):
        blocks = build_timetable_blocks(
            self.catalog, {"A": "A-old"}, {"A": "A-old"}
        )
        self.assertTrue(all(not block.changed for block in blocks))

    def test_mixed_changes_only_highlight_changed_course(self):
        blocks = build_timetable_blocks(
            self.catalog, {"A": "A-new", "B": "B-1"},
            {"A": "A-old", "B": "B-1"},
        )
        self.assertTrue(all(b.changed for b in blocks if b.course_id == "A"))
        self.assertTrue(all(not b.changed for b in blocks if b.course_id == "B"))

    def test_initial_view_has_no_highlights(self):
        blocks = build_timetable_blocks(self.catalog, {"A": "A-old"})
        self.assertTrue(all(not block.changed for block in blocks))

    def test_empty_schedule_produces_no_blocks(self):
        self.assertEqual(build_timetable_blocks(self.catalog, {}), [])

    def test_unknown_section_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid timetable"):
            build_timetable_blocks(self.catalog, {"A": "MISSING"})

    def test_format_time(self):
        self.assertEqual(format_time(9 * 60 + 30), "09:30")
        self.assertEqual(format_time(24 * 60), "24:00")

    def test_create_blocked_time(self):
        block = create_time_block("Tue", "10:00", "11:30")
        self.assertEqual((block.day, block.start, block.end, block.component),
                         ("Tue", 600, 690, "blocked"))

    def test_invalid_blocked_time_rejected(self):
        with self.assertRaises(ValueError):
            create_time_block("Mon", "11:00", "10:00")

    def test_generated_catalog_expands_selected_options(self):
        catalog = load_catalog(
            Path(__file__).resolve().parents[1] / "data" / "courses.json"
        )
        first_id = next(iter(catalog))
        option = catalog[first_id].options[0]
        blocks = build_timetable_blocks(catalog, {first_id: option.option_id})
        self.assertEqual(len(blocks), len(option.meetings))


if __name__ == "__main__":
    unittest.main()
