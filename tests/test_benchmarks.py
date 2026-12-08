"""Tests for experiment design, validity checks, and CSV exports."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from smartschedule.benchmarks import (
    generate_scenarios,
    run_experiments,
    save_results,
    summarize,
)
from smartschedule.data_loader import load_catalog


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = load_catalog(
            Path(__file__).resolve().parents[1]
            / "data" / "courses.json"
        )

    def test_seed_reproduces_scenarios(self):
        first = generate_scenarios(
            self.catalog, seed=3106, per_size=3
        )
        second = generate_scenarios(
            self.catalog, seed=3106, per_size=3
        )
        self.assertEqual(first, second)

    def test_scenarios_have_requested_sizes(self):
        scenarios = generate_scenarios(
            self.catalog, per_size=20
        )
        self.assertEqual(len(scenarios), 63)

        for size in (4, 6, 8):
            normal = [
                s for s in scenarios
                if s["course_count"] == size
                and s["kind"] == "normal"
            ]
            self.assertEqual(len(normal), 20)
            self.assertTrue(
                all(
                    len(set(s["courses"])) == size
                    for s in normal
                )
            )

    def test_both_normal_disruption_types_present(self):
        scenarios = generate_scenarios(
            self.catalog, per_size=4, sizes=(4,)
        )
        types = {
            s["disruption_type"]
            for s in scenarios if s["kind"] == "normal"
        }
        self.assertEqual(
            types,
            {"blocked_meeting", "section_unavailable"},
        )

    def test_run_has_all_comparison_methods(self):
        manifest, rows, _ = run_experiments(
            self.catalog, per_size=2, sizes=(4,)
        )
        self.assertEqual(len(manifest), 3)
        self.assertEqual(len(rows), 21)

        self.assertEqual(
            {
                r["method"] for r in rows
                if r["phase"] == "disrupted"
            },
            {
                "backtracking",
                "mrv_forward_checking",
                "preference_generation",
                "minimum_disruption_repair",
            },
        )

    def test_every_returned_timetable_is_valid(self):
        _, rows, _ = run_experiments(
            self.catalog, per_size=2, sizes=(4,)
        )
        self.assertTrue(
            all(r["valid"] for r in rows if r["found"])
        )

    def test_impossible_cases_are_unsolved(self):
        _, rows, _ = run_experiments(
            self.catalog,
            per_size=1,
            sizes=(4, 6, 8),
        )
        impossible = [
            r for r in rows
            if r["kind"] == "impossible"
            and r["phase"] == "disrupted"
        ]
        self.assertEqual(len(impossible), 12)
        self.assertTrue(
            all(not r["found"] for r in impossible)
        )

    def test_repair_is_no_worse_than_regeneration_in_changes(self):
        _, rows, _ = run_experiments(
            self.catalog, per_size=4, sizes=(4,)
        )
        by_id = {}

        for row in rows:
            if (
                row["phase"] == "disrupted"
                and row["kind"] == "normal"
            ):
                by_id.setdefault(
                    row["scenario_id"], {}
                )[row["method"]] = row

        for methods in by_id.values():
            repaired = methods["minimum_disruption_repair"]
            regenerated = methods["preference_generation"]

            if repaired["found"] and regenerated["found"]:
                self.assertLessEqual(
                    repaired["changed_courses"],
                    regenerated["changed_courses"],
                )

    def test_summary_separates_impossible_cases(self):
        _, rows, summary = run_experiments(
            self.catalog, per_size=2, sizes=(4,)
        )
        self.assertEqual(summary, summarize(rows))

        matching = [
            s for s in summary
            if s["kind"] == "impossible"
            and s["phase"] == "disrupted"
        ]
        self.assertEqual(len(matching), 4)
        self.assertTrue(
            all(
                s["success_rate_pct"] == 0
                for s in matching
            )
        )

    def test_export_creates_parseable_files(self):
        manifest, rows, summary = run_experiments(
            self.catalog, per_size=1, sizes=(4,)
        )

        with tempfile.TemporaryDirectory() as directory:
            save_results(
                directory, manifest, rows, summary,
                seed=42, per_size=1
            )

            data = json.loads(
                (
                    Path(directory)
                    / "benchmark_scenarios.json"
                ).read_text()
            )
            self.assertEqual(data["seed"], 42)
            self.assertEqual(len(data["scenarios"]), 2)

            metadata = json.loads(
                (
                    Path(directory)
                    / "benchmark_environment.json"
                ).read_text()
            )
            self.assertIn("python_version", metadata)

            with (
                Path(directory) / "benchmark_results.csv"
            ).open(newline="") as f:
                self.assertEqual(
                    len(list(csv.DictReader(f))), len(rows)
                )

            with (
                Path(directory) / "benchmark_summary.csv"
            ).open(newline="") as f:
                self.assertEqual(
                    len(list(csv.DictReader(f))), len(summary)
                )

    def test_invalid_scenario_count_rejected(self):
        with self.assertRaises(ValueError):
            generate_scenarios(
                self.catalog, per_size=0
            )


if __name__ == "__main__":
    unittest.main()
