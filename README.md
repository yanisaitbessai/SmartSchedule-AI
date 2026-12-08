# SmartSchedule AI
# Yanis Ait Bessai
# 101313744

**COMP 3106 Fall 2026 — Individual Project**

Constraint-Based Timetable Generation and Minimum-Disruption Repair.

## Current milestone: Week 4 complete — GUI and Reproducible Benchmarks

The project supports:

- A deterministic synthetic dataset of **20 fictional courses and 49 section options**, including linked lectures, tutorials, and labs.
- Hard-constraint validation: exactly one available section per requested course, no overlapping classes, and no blocked meeting times.
- Basic backtracking; Minimum Remaining Values (MRV) with forward checking.
- Weighted student preference penalties for early starts, long gaps, and preferred free days.
- Preference-optimized generation over feasible schedules.
- Branch-and-bound minimum-disruption repair that minimizes changed sections first, then preference penalty.
- Comparison with regeneration, which ignores the original timetable's section selections.
- A **Tkinter weekly timetable interface** supporting course selection, preferences, disruptions, three timetable views, and orange change highlights.
- **Reproducible benchmark scenarios and CSV exports** for algorithm comparison and the final report.

**Still planned for Week 5:** final analysis and plots, project report, and demonstration preparation. No performance advantage is assumed in advance.

## Requirements and setup

- Python 3.10 or newer (tested with Python 3.13 on Windows).
- Tkinter is included in standard Windows Python installations.
- No third-party Python packages required.

All commands below assume PowerShell is open in the project root.

## Launch the interactive interface

```powershell
py -3 -m smartschedule.gui
```

1. Select 1–8 courses; four are selected by default.
2. Choose earliest preferred start, maximum preferred gap, and preferred days off.
3. Click **Generate preference-optimized timetable**.
4. Make a selected section unavailable or block a weekday time interval.
5. Click **Repair and compare with regeneration**.
6. Switch between **Original**, **Repair**, and **Regeneration**. Orange outlines mark changed selections; the details panel shows the metrics.

**Live demo suggestion:** Keep the first four courses with Friday as a preferred free day, generate a timetable, then make the selected `DEMO002` option unavailable.

## Run the benchmarks (Week 4, Step 2)

```powershell
py -3 -m scripts.run_benchmarks
```

The default suite uses fixed seed **3106** and contains:

- **20 regular scenarios with 4 courses**.
- **20 regular scenarios with 6 courses**.
- **20 regular scenarios with 8 courses**.
- **3 additional deliberately impossible scenarios** (one at each size).
- Two types of regular disruption: removing one section from the original timetable and blocking one of its existing meetings.
- Varying student preferences for start times, gaps, and preferred free days.

The benchmark runs basic backtracking, MRV with forward checking, and preference-optimized generation before disruptions. After each disruption, it compares those methods with minimum-disruption repair. The original timetable used in the comparison is the preference-optimized schedule generated *before* the disruption. All returned schedules are independently checked with the hard-constraint validator.

The command writes these files to `results/`:

- `benchmark_scenarios.json`: seeded scenario descriptions, original timetables, and disruptions.
- `benchmark_results.csv`: measurements for each individual solver run.
- `benchmark_summary.csv`: averages and success counts by course count, condition, phase, and method.
- `benchmark_environment.json`: runtime environment descriptors, Python version, and run timestamp.

The metrics include success/failure, hard-constraint validity, runtime in milliseconds, attempted section assignments, preference penalty, changed course selections, and branch-and-bound pruning. **Only successful disrupted runs contribute to the average preference penalty and section-change count.** Deliberately impossible cases have no valid solution by design: zero schedules found is the *correct* outcome for them.

To run a small smoke check, or use a different seed:

```powershell
py -3 -m scripts.run_benchmarks --instances 2 --output results/smoke
py -3 -m scripts.run_benchmarks --seed 3106 --instances 20
```

The second command recreates the full default results in `results/`. The random seed reproduces course selections, preferences, and disruptions; **elapsed time is not deterministic** and will vary by machine and load. Do not interpret a single scenario as a guarantee of speedup.

## Console demo and tests

```powershell
py -3 main.py
py -3 -m unittest discover -s tests -v
```

Regenerate the fictional dataset with its fixed seed:

```powershell
py -3 scripts/generate_dataset.py
```

## Main files

- `data/courses.json`: fictional course and section options.
- `scripts/generate_dataset.py`: deterministic catalog generation.
- `smartschedule/models.py`, `data_loader.py`, `validation.py`: models and hard constraints.
- `smartschedule/backtracking.py`: chronological backtracking baseline.
- `smartschedule/heuristic_search.py`: MRV and forward checking.
- `smartschedule/preferences.py`, `preference_search.py`: soft-constraint scoring and minimum-penalty generation.
- `smartschedule/repair.py`: minimum-change repair with branch-and-bound.
- `smartschedule/weekly_view.py`, `gui.py`: display-ready meeting blocks and interactive GUI.
- `smartschedule/benchmarks.py`: reproducible scenarios, timing, checks, aggregation, and CSV export.
- `scripts/run_benchmarks.py`: command-line benchmark runner.
- `tests/`: unit tests for validation, algorithms, repair, GUI data, and benchmarks.
- `main.py`: original console demonstration.
- `results/`: benchmark outputs and documentation.

## Constraints and evaluation definitions

**Hard constraints:** exactly one available section combination per requested course, all linked lecture/tutorial/lab meetings included together, no overlapping meetings, and no blocked intervals. Adjacent meetings are allowed.

**Soft preference cost (lower is better):** by default, one point for each minute a meeting begins before 10:00 AM; one point for each gap minute over 60 minutes; and 180 points for each preferred free day containing a class. These are illustrative project-defined weights, not empirically surveyed student preferences.

**Repair objective:** minimize changed selections, then minimize preference penalty among equally stable solutions. **Regeneration objective:** minimize preference penalty without considering the original selections. Comparing their changed-section counts measures disruption to the old timetable.

**Search effort:** `nodes_explored` is the number of **attempted section assignments**, not the number of all tree nodes. `branches_pruned` counts objective-bound cutoffs by the repair solver. The benchmark measures solver runtime with `time.perf_counter_ns`; hardware and Python version influence timing.

## Project milestones

1. Nov. 9–15: dataset, constraints, validator, tests — complete.
2. Nov. 16–22: backtracking, MRV, forward checking, feasible/impossible tests — complete.
3. Nov. 23–29: preferences, branch-and-bound repair, regeneration comparison — complete.
4. Nov. 30–Dec. 6: interactive timetable and reproducible benchmark framework with initial results — complete.
5. Dec. 7–11: final experiments, plots, documentation, report, and live demonstration — remaining work.

**Data note:** The synthetic catalog does not represent live Carleton University enrollment data.
