"""Tests for preference penalties and preference-optimized generation."""

import unittest
from itertools import product
from pathlib import Path

from smartschedule.backtracking import solve_backtracking
from smartschedule.data_loader import load_catalog
from smartschedule.models import Course, Meeting, Preferences, SectionOption
from smartschedule.preference_search import solve_preferred_schedule
from smartschedule.preferences import PreferenceWeights, score_schedule
from smartschedule.validation import validate_schedule


class PreferenceTests(unittest.TestCase):
    def setUp(self) -> None:
        m = Meeting
        self.catalog = {
            "A": Course("A", "Course A", (
                SectionOption("A-early", "A", (m("Mon", 540, 600),)),
                SectionOption("A-late", "A", (m("Tue", 600, 660),)),
            )),
            "B": Course("B", "Course B", (
                SectionOption("B-gap", "B", (m("Mon", 720, 780),)),
                SectionOption("B-free", "B", (m("Thu", 600, 660),)),
            )),
        }

    def test_no_violations_have_zero_cost(self):
        result = score_schedule(self.catalog, ["A"], {"A": "A-late"})
        self.assertEqual(result.total, 0)

    def test_early_penalty_counts_minutes_before_threshold(self):
        result = score_schedule(self.catalog, ["A"], {"A": "A-early"})
        self.assertEqual(result.early_minutes, 60)
        self.assertEqual(result.total, 60)

    def test_excess_gap_penalizes_only_minutes_over_limit(self):
        result = score_schedule(
            self.catalog, ["A", "B"], {"A": "A-early", "B": "B-gap"},
            Preferences(avoid_classes_before=0, preferred_max_gap_minutes=60),
        )
        self.assertEqual(result.excess_gap_minutes, 60)
        self.assertEqual(result.total, 60)

    def test_free_day_penalty_is_once_per_day(self):
        result = score_schedule(
            self.catalog, ["A", "B"], {"A": "A-early", "B": "B-gap"},
            Preferences(avoid_classes_before=0, preferred_days_off=("Mon",)),
        )
        self.assertEqual(result.missed_days_off, 1)
        self.assertEqual(result.total, 240)

    def test_weighted_components_add_up(self):
        result = score_schedule(
            self.catalog, ["A", "B"], {"A": "A-early", "B": "B-gap"},
            Preferences(preferred_days_off=("Mon",)),
        )
        self.assertEqual(
            (result.early_minutes, result.excess_gap_minutes,
             result.missed_days_off, result.total),
            (60, 60, 1, 300),
        )

    def test_custom_weights_change_score(self):
        result = score_schedule(
            self.catalog, ["A", "B"], {"A": "A-early", "B": "B-gap"},
            Preferences(preferred_days_off=("Mon",)),
            PreferenceWeights(early=2, gaps=3, days_off=100),
        )
        self.assertEqual(result.total, 400)

    def test_adjacent_meetings_create_no_gap(self):
        m = Meeting
        catalog = {
            "X": Course("X", "X", (SectionOption("X-1", "X", (m("Mon", 600, 660),)),)),
            "Y": Course("Y", "Y", (SectionOption("Y-1", "Y", (m("Mon", 660, 720),)),)),
        }
        result = score_schedule(catalog, ["X", "Y"], {"X": "X-1", "Y": "Y-1"})
        self.assertEqual(result.excess_gap_minutes, 0)

    def test_invalid_schedule_is_not_scored(self):
        with self.assertRaisesRegex(ValueError, "invalid timetable"):
            score_schedule(self.catalog, ["A", "B"], {"A": "A-early"})

    def test_invalid_day_preference_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "weekdays"):
            score_schedule(self.catalog, [], {}, Preferences(preferred_days_off=("Sun",)))

    def test_duplicate_day_preference_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            score_schedule(self.catalog, [], {}, Preferences(preferred_days_off=("Mon", "Mon")))

    def test_negative_gap_preference_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "negative"):
            score_schedule(self.catalog, [], {}, Preferences(preferred_max_gap_minutes=-1))

    def test_negative_weights_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "negative"):
            PreferenceWeights(early=-1)

    def test_optimizer_finds_lower_cost_than_first_valid_schedule(self):
        requested = ["A", "B"]
        preferences = Preferences(preferred_days_off=("Mon",))
        baseline = solve_backtracking(self.catalog, requested)
        result = solve_preferred_schedule(self.catalog, requested, preferences)
        self.assertEqual(result.schedule, {"A": "A-late", "B": "B-free"})
        self.assertEqual(result.score.total, 0)
        self.assertLess(
            result.score.total,
            score_schedule(self.catalog, requested, baseline.schedule, preferences).total,
        )

    def test_optimizer_respects_unavailable_options(self):
        result = solve_preferred_schedule(
            self.catalog, ["A"], unavailable_options={"A-late"}
        )
        self.assertEqual(result.schedule, {"A": "A-early"})
        self.assertEqual(result.score.total, 60)

    def test_optimizer_respects_blocked_meetings(self):
        block = [Meeting("Tue", 600, 660)]
        result = solve_preferred_schedule(
            self.catalog, ["A", "B"], blocked_meetings=block
        )
        self.assertEqual(result.schedule["A"], "A-early")
        self.assertEqual(
            validate_schedule(
                self.catalog, ["A", "B"], result.schedule,
                blocked_meetings=block,
            ), [],
        )

    def test_optimizer_reports_impossible_instance(self):
        result = solve_preferred_schedule(
            self.catalog, ["A"], unavailable_options={"A-early", "A-late"}
        )
        self.assertIsNone(result.schedule)
        self.assertIsNone(result.score)
        self.assertEqual(result.nodes_explored, 0)

    def test_optimizer_handles_empty_request(self):
        result = solve_preferred_schedule(self.catalog, [])
        self.assertEqual(result.schedule, {})
        self.assertEqual(result.score.total, 0)
        self.assertEqual(result.nodes_explored, 0)

    def test_optimizer_rejects_unknown_course(self):
        with self.assertRaisesRegex(ValueError, "Unknown course"):
            solve_preferred_schedule(self.catalog, ["UNKNOWN"])

    def test_optimizer_rejects_duplicate_courses(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            solve_preferred_schedule(self.catalog, ["A", "A"])

    def test_optimizer_matches_exhaustive_four_course_optimum(self):
        path = Path(__file__).resolve().parents[1] / "data" / "courses.json"
        catalog = load_catalog(path)
        requested = list(catalog)[:4]
        preferences = Preferences(preferred_days_off=("Fri",))
        unavailable = {"DEMO003-A"}
        all_costs = []
        option_lists = [catalog[course_id].options for course_id in requested]
        for combination in product(*option_lists):
            schedule = {
                course_id: option.option_id
                for course_id, option in zip(requested, combination)
            }
            if not validate_schedule(catalog, requested, schedule, unavailable):
                all_costs.append(
                    score_schedule(catalog, requested, schedule, preferences).total
                )
        result = solve_preferred_schedule(
            catalog, requested, preferences, unavailable_options=unavailable
        )
        self.assertTrue(all_costs)
        self.assertEqual(result.score.total, min(all_costs))

    def test_generated_catalog_produces_valid_scored_schedule(self):
        path = Path(__file__).resolve().parents[1] / "data" / "courses.json"
        catalog = load_catalog(path)
        requested = list(catalog)[:4]
        unavailable = {"DEMO003-A"}
        result = solve_preferred_schedule(
            catalog, requested, Preferences(preferred_days_off=("Fri",)),
            unavailable_options=unavailable,
        )
        self.assertIsNotNone(result.schedule)
        self.assertEqual(
            validate_schedule(catalog, requested, result.schedule, unavailable), []
        )
        self.assertEqual(
            score_schedule(
                catalog, requested, result.schedule,
                Preferences(preferred_days_off=("Fri",))
            ), result.score,
        )


if __name__ == "__main__":
    unittest.main()
