# SmartSchedule AI
# Yanis Ait Bessai
# 101313744

**COMP 3106 Fall 2026 — Individual Project**

Constraint-Based Timetable Generation and Minimum-Disruption Repair.

## Current milestone (Week 2, Step 1): Basic Backtracking Search

This project currently includes:

- A reproducible synthetic catalog of **20 fictional courses** with **2–4 alternative section combinations** each.
- Course/meeting data models, including linked lecture + tutorial/lab meetings.
- Validation of hard constraints: exactly one option for each requested course, no overlapping meetings, and no unavailable or time-blocked sections.
- Basic backtracking search to automatically generate a conflict-free timetable.
- Detection of impossible scheduling cases where no valid timetable exists.
- Search-node counting to measure how many section assignments are attempted.
- Unit tests for validation and backtracking.
- A console program demonstrating automatic timetable generation.

**Not implemented yet:** MRV, forward checking, preference optimization, branch-and-bound repair, graphical interface, and benchmark results. These are future milestones.

## Run

From the project folder:

```powershell
py -3 -m unittest discover -s tests -v
py -3 main.py
```

To regenerate the catalog with the same seed (3106):

```powershell
py -3 scripts/generate_dataset.py
```

## Key Files

- `data/courses.json`: fictional section choices and meeting times
- `scripts/generate_dataset.py`: deterministic data generator
- `smartschedule/models.py`: Meeting, SectionOption, Course, Preferences
- `smartschedule/data_loader.py`: JSON loader and catalog validation
- `smartschedule/validation.py`: hard-constraint checks
- `smartschedule/backtracking.py`: basic backtracking scheduler and search-node counting
- `tests/test_validation.py`: constraint unit tests
- `tests/test_backtracking.py`: backtracking unit tests
- `main.py`: demonstration of automatic timetable generation

## Constraint Definitions

**Hard constraints:** Every requested course is assigned exactly one available option; each option bundles any required lecture/tutorial/lab meetings; no pair of meetings overlaps; none can occupy a blocked time. Two adjacent meetings where one ends when the other starts do not conflict.

**Soft preferences (planned):** Avoid early start times, minimize timetable gaps, and retain chosen free days. These will be scored during the optimization milestone and are not used for validation.

## Backtracking Algorithm

The basic backtracking algorithm generates a valid timetable by trying available section combinations.

1. Select the next requested course.
2. Try one of its available section combinations.
3. Check whether the selection satisfies the hard constraints.
4. If the selection is valid, continue to the next course.
5. If a conflict occurs, try another section or backtrack to an earlier course.
6. Return a complete timetable when all courses have been assigned, or report that no solution exists.

The algorithm also counts the number of section assignments attempted. This will allow comparisons with MRV and forward checking.

This implementation is the baseline algorithm. It does not yet use search heuristics or preference optimization.

## Planned Milestones

1. Nov. 9–15: Repository, fictional dataset, models, hard/soft constraints, validator and tests.
2. Nov. 16–22: Plain backtracking; MRV and forward checking; feasible/impossible-case tests.
3. Nov. 23–29: Preference scoring, minimum-change branch-and-bound repair, regeneration comparison.
4. Nov. 30–Dec. 6: Basic interactive timetable view; reproducible benchmarks and initial metrics.
5. Dec. 7–11: Full experiments, charts, documentation, report, rehearsal and demonstration.

**Data note:** These are fictional courses and times, not live Carleton University registration data.
