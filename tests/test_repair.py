"""Unit tests for minimum-disruption repair and regeneration comparison."""

import unittest
from itertools import product
from pathlib import Path

from smartschedule.data_loader import load_catalog
from smartschedule.models import Course, Meeting, Preferences, SectionOption
from smartschedule.preference_search import solve_preferred_schedule
from smartschedule.preferences import PreferenceWeights, score_schedule
from smartschedule.repair import count_changed_sections, repair_timetable
from smartschedule.validation import validate_schedule


class RepairTests(unittest.TestCase):
    def setUp(self) -> None:
        m = Meeting
        self.catalog = {
            "A": Course("A", "Course A", (
                SectionOption("A-old", "A", (m("Mon", 540, 600),)),
                SectionOption("A-new", "A", (m("Tue", 660, 720),)),
            )),
            "B": Course("B", "Course B", (
                SectionOption("B-old", "B", (m("Tue", 540, 600),)),
                SectionOption("B-new", "B", (m("Thu", 660, 720),)),
            )),
            "C": Course("C", "Course C", (
                SectionOption("C-old", "C", (m("Wed", 540, 600),)),
                SectionOption("C-new", "C", (m("Fri", 660, 720),)),
            )),
        }
        self.requested = ["A", "B", "C"]
        self.original = {"A": "A-old", "B": "B-old", "C": "C-old"}
        self.preferences = Preferences(preferred_days_off=("Mon",))

    def test_no_disruption_preserves_original(self):
        result = repair_timetable(self.catalog, self.requested, self.original)
        self.assertEqual(result.schedule, self.original)
        self.assertEqual(result.changed_courses, 0)
        self.assertEqual(result.score.total, 180)

    def test_unavailable_selected_section_requires_change(self):
        result = repair_timetable(
            self.catalog, self.requested, self.original,
            unavailable_options={"A-old"},
        )
        self.assertEqual(result.schedule, {
            "A": "A-new", "B": "B-old", "C": "C-old"
        })
        self.assertEqual(result.changed_courses, 1)
        self.assertEqual(
            validate_schedule(
                self.catalog, self.requested, result.schedule, {"A-old"}
            ), [],
        )

    def test_repair_prioritizes_stability_over_preference(self):
        unavailable = {"A-old"}
        repair = repair_timetable(
            self.catalog, self.requested, self.original,
            self.preferences, unavailable_options=unavailable,
        )
        regenerated = solve_preferred_schedule(
            self.catalog, self.requested, self.preferences,
            unavailable_options=unavailable,
        )
        self.assertEqual(repair.changed_courses, 1)
        self.assertEqual(
            count_changed_sections(self.requested, self.original, regenerated.schedule), 3
        )
        self.assertLess(regenerated.score.total, repair.score.total)

    def test_second_objective_prefers_lower_cost_among_one_change_repairs(self):
        m = Meeting
        catalog = {
            "A": Course("A", "A", (
                SectionOption("A-old", "A", (m("Mon", 540, 600),)),
                SectionOption("A-early", "A", (m("Tue", 480, 540),)),
                SectionOption("A-late", "A", (m("Tue", 660, 720),)),
            )),
        }
        result = repair_timetable(
            catalog, ["A"], {"A": "A-old"},
            unavailable_options={"A-old"},
        )
        self.assertEqual(result.schedule, {"A": "A-late"})
        self.assertEqual(result.changed_courses, 1)
        self.assertEqual(result.score.total, 0)

    def test_custom_weights_control_tie_breaking(self):
        m = Meeting
        catalog = {"A": Course("A", "A", (
            SectionOption("A-old", "A", (m("Mon", 540, 600),)),
            SectionOption("A-early", "A", (m("Mon", 570, 630),)),
            SectionOption("A-free", "A", (m("Tue", 540, 600),)),
        ))}
        result = repair_timetable(
            catalog, ["A"], {"A": "A-old"},
            Preferences(preferred_days_off=("Mon",)),
            unavailable_options={"A-old"},
            weights=PreferenceWeights(early=10, gaps=1, days_off=1),
        )
        self.assertEqual(result.schedule, {"A": "A-early"})
        self.assertEqual(result.score.total, 301)

    def test_blocked_meeting_repaired(self):
        blocked = [Meeting("Mon", 540, 600)]
        result = repair_timetable(
            self.catalog, self.requested, self.original,
            blocked_meetings=blocked,
        )
        self.assertEqual(result.changed_courses, 1)
        self.assertEqual(result.schedule["A"], "A-new")
        self.assertEqual(validate_schedule(
            self.catalog, self.requested, result.schedule,
            blocked_meetings=blocked,
        ), [])

    def test_impossible_case_returns_none(self):
        result = repair_timetable(
            self.catalog, self.requested, self.original,
            unavailable_options={"A-old", "A-new"},
        )
        self.assertIsNone(result.schedule)
        self.assertIsNone(result.changed_courses)
        self.assertIsNone(result.score)

    def test_internal_section_conflicts_are_rejected(self):
        m = Meeting
        catalog = {
            "A": Course("A", "A", (
                SectionOption("A-old", "A", (m("Mon", 540, 600),)),
                SectionOption("A-bad", "A", (
                    m("Tue", 600, 660, "lecture"),
                    m("Tue", 630, 690, "lab"),
                )),
                SectionOption("A-good", "A", (
                    m("Tue", 600, 660, "lecture"),
                    m("Wed", 600, 660, "lab"),
                )),
            )),
        }
        result = repair_timetable(
            catalog, ["A"], {"A": "A-old"},
            unavailable_options={"A-old"},
        )
        self.assertEqual(result.schedule, {"A": "A-good"})

    def test_linked_labs_respected(self):
        m = Meeting
        linked = Course("D", "D", (
            SectionOption("D-old", "D", (
                m("Fri", 600, 660, "lecture"),
                m("Thu", 660, 720, "lab"),
            )),
            SectionOption("D-new", "D", (
                m("Fri", 600, 660, "lecture"),
                m("Tue", 660, 720, "lab"),
            )),
        ))
        catalog = {**self.catalog, "D": linked}
        old = {**self.original, "D": "D-old"}
        result = repair_timetable(
            catalog, self.requested + ["D"], old,
            unavailable_options={"D-old"},
        )
        self.assertEqual(result.schedule["D"], "D-new")
        self.assertEqual(result.changed_courses, 1)

    def test_branch_and_bound_actually_prunes(self):
        result = repair_timetable(
            self.catalog, self.requested, self.original,
            unavailable_options={"A-old"},
        )
        self.assertGreater(result.branches_pruned, 0)

    def test_invalid_original_missing_course_rejected(self):
        with self.assertRaisesRegex(ValueError, "Original timetable is invalid"):
            repair_timetable(self.catalog, self.requested, {"A": "A-old"})

    def test_invalid_original_overlap_rejected(self):
        m = Meeting
        catalog = {**self.catalog, "D": Course("D", "D", (
            SectionOption("D-1", "D", (m("Mon", 570, 630),)),
        ))}
        old = {**self.original, "D": "D-1"}
        with self.assertRaisesRegex(ValueError, "Original timetable is invalid"):
            repair_timetable(catalog, self.requested + ["D"], old)

    def test_unknown_course_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown course"):
            repair_timetable(self.catalog, ["MISSING"], {})

    def test_duplicate_request_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            repair_timetable(self.catalog, ["A", "A"], {"A": "A-old"})

    def test_empty_request(self):
        result = repair_timetable(self.catalog, [], {})
        self.assertEqual(result.schedule, {})
        self.assertEqual(result.changed_courses, 0)
        self.assertEqual(result.score.total, 0)

    def test_invalid_preferences_rejected_in_infeasible_case(self):
        with self.assertRaisesRegex(ValueError, "weekdays"):
            repair_timetable(
                self.catalog, ["A"], {"A": "A-old"},
                Preferences(preferred_days_off=("Sun",)),
                unavailable_options={"A-old", "A-new"},
            )

    def test_matches_exhaustive_lexicographic_optimum(self):
        requested = self.requested
        preferences = self.preferences
        unavailable = {"A-old"}
        candidates = []
        for options in product(*(self.catalog[cid].options for cid in requested)):
            candidate = {cid: option.option_id for cid, option in zip(requested, options)}
            if not validate_schedule(self.catalog, requested, candidate, unavailable):
                candidates.append((
                    count_changed_sections(requested, self.original, candidate),
                    score_schedule(self.catalog, requested, candidate, preferences).total,
                ))
        self.assertTrue(candidates)
        result = repair_timetable(
            self.catalog, requested, self.original, preferences,
            unavailable_options=unavailable,
        )
        self.assertEqual((result.changed_courses, result.score.total), min(candidates))

    def test_generated_catalog_repair_not_worse_than_regeneration_changes(self):
        catalog = load_catalog(Path(__file__).resolve().parents[1] / "data" / "courses.json")
        requested = list(catalog)[:4]
        preferences = Preferences(preferred_days_off=("Fri",))
        original = solve_preferred_schedule(catalog, requested, preferences).schedule
        removed = original["DEMO003"]
        repaired = repair_timetable(
            catalog, requested, original, preferences,
            unavailable_options={removed},
        )
        regenerated = solve_preferred_schedule(
            catalog, requested, preferences,
            unavailable_options={removed},
        )
        self.assertIsNotNone(repaired.schedule)
        self.assertIsNotNone(regenerated.schedule)
        self.assertEqual(validate_schedule(
            catalog, requested, repaired.schedule, {removed}
        ), [])
        self.assertLessEqual(
            repaired.changed_courses,
            count_changed_sections(requested, original, regenerated.schedule),
        )
        self.assertEqual(
            repaired.score,
            score_schedule(catalog, requested, repaired.schedule, preferences),
        )


if __name__ == "__main__":
    unittest.main()
