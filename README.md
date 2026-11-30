# SmartSchedule AI
# Yanis Ait Bessai
# 101313744

**COMP 3106 Fall 2026 — Individual Project**

Constraint-Based Timetable Generation and Minimum-Disruption Repair.

## Current milestone: Week 3, Step 1 — Preference Scoring

The project currently supports:

- A reproducible fictional dataset of **20 courses / 49 section choices**, including linked lectures, tutorials, and labs.
- Hard constraints: one available section combination per selected course, no overlapping classes or blocked times.
- Baseline backtracking and MRV with forward checking.
- **Weighted soft preference scoring** for early starts, long gaps between classes, and missed preferred free days.
- **Preference-optimized timetable generation** using exhaustive search over feasible schedules with MRV and forward checking.
- Automated tests for valid/impossible scheduling and preference calculations.
- A console demo comparing hard-constraint validity, preference penalties, and attempted assignments.

**Not implemented yet:** minimum-change branch-and-bound repair, the interactive weekly timetable interface, and full benchmark experiments.

## Requirements and commands

Python 3.10+; no third-party Python packages are required.

```powershell
py -3 -m unittest discover -s tests -v
py -3 main.py
```

To regenerate the dataset with fixed seed 3106:

```powershell
py -3 scripts/generate_dataset.py
```

## Main files

- `data/courses.json`: fictional course/section meeting times
- `scripts/generate_dataset.py`: deterministic dataset generator
- `smartschedule/models.py`: course, section, meeting, and preference models
- `smartschedule/data_loader.py`: catalog loader and checks
- `smartschedule/validation.py`: hard-constraint validation
- `smartschedule/backtracking.py`: baseline backtracking search
- `smartschedule/heuristic_search.py`: MRV and forward checking
- `smartschedule/preferences.py`: weighted preference score calculation
- `smartschedule/preference_search.py`: exact minimum-penalty schedule generation
- `tests/test_validation.py`, `tests/test_backtracking.py`, `tests/test_heuristic_search.py`, `tests/test_preferences.py`: unit tests
- `main.py`: console comparison and demonstration

## Hard and soft constraints

Hard constraints must always be satisfied: exactly one available option per requested course; linked meetings stay together; no overlapping meetings or blocked times. Adjacent classes are allowed.

Soft preferences are **penalties (lower is better)**:

- **Early starts:** 1 point per minute that any class starts before the preferred threshold (default 10:00).
- **Long gaps:** 1 point per minute exceeding the preferred maximum gap (default 60 minutes) between consecutive meetings on the same day.
- **Lost free days:** 180 points per preferred day off that contains any class.

The weights can be customized with `PreferenceWeights(early=..., gaps=..., days_off=...)`. These are illustrative project-defined costs, **not** externally validated student preferences. The optimization searches for a *globally lowest-cost feasible timetable* and retains the first timetable in case of an equal score. It enumerates feasible solutions, so performance can deteriorate as the number of courses increases; performance measurements are planned for Weeks 4–5.

`nodes_explored` counts **attempted section assignments**, not all search-tree nodes. Both search algorithms and the optimizer report this count using the same convention.

## Milestones

1. Nov. 9–15: repository, fictional dataset, models, constraints, validator, tests — complete.
2. Nov. 16–22: backtracking, MRV, forward checking, feasible/impossible tests — complete.
3. Nov. 23–29: preferences and preference-aware generation (Step 1); branch-and-bound minimum-change repair and comparison against regeneration (Step 2).
4. Nov. 30–Dec. 6: interactive weekly timetable and benchmark scenarios.
5. Dec. 7–11: experiments, charts, report, documentation, and live demonstration.

**Data note:** The catalog is synthetic and does not represent actual Carleton University course registration data.
