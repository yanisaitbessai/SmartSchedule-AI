# SmartSchedule AI
# Yanis Ait Bessai
# 101313744

**COMP 3106 Fall 2026 — Individual Project**

Constraint-Based Timetable Generation and Minimum-Disruption Repair.

## Current milestone (Nov. 9–15): Data, constraints, and unit tests

This is my **Week 1 starter**, not the finished AI project. It currently includes:

- A reproducible synthetic catalog of **20 fictional courses** with **2–4 alternative section combinations** each.
- Course/meeting data models, including linked lecture + tutorial/lab meetings.
- Validation of hard constraints: exactly one option for each requested course, no overlapping meetings, and no unavailable or time-blocked sections.
- Unit tests for valid and invalid cases.
- A small console program that shows the validator detecting an unavailable time slot.

**Not implemented yet:** automatic timetable generation, backtracking, MRV, forward checking, preference optimization, branch-and-bound repair, graphical interface, and benchmark results. These are future weekly milestones, not claims of current functionality.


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

## Key files

- `data/courses.json`: fictional section choices and meeting times
- `scripts/generate_dataset.py`: deterministic data generator
- `smartschedule/models.py`: Meeting, SectionOption, Course, Preferences
- `smartschedule/data_loader.py`: JSON loader and catalog validation
- `smartschedule/validation.py`: hard-constraint checks
- `tests/test_validation.py`: constraint unit tests
- `main.py`: basic demonstration of the Week 1 validator

## Constraint definitions

**Hard constraints:** every requested course is assigned exactly one available option; each option bundles any required lecture/tutorial/lab meetings; no pair of meetings overlaps; none can occupy a blocked time. Two adjacent meetings where one ends when the other starts do not conflict.

**Soft preferences (planned):** avoid early start times, minimize timetable gaps, and retain chosen free days. These will be scored during the optimization milestone and are not used for validation.

## Planned milestones

1. Nov. 9–15: repository, fictional dataset, models, hard/soft constraints, validator and tests.
2. Nov. 16–22: plain backtracking; MRV and forward checking; feasible/impossible-case tests.
3. Nov. 23–29: preference scoring, minimum-change branch-and-bound repair, regeneration comparison.
4. Nov. 30–Dec. 6: basic interactive timetable view; reproducible benchmarks and initial metrics.
5. Dec. 7–11: full experiments, charts, documentation, report, rehearsal and demonstration.

**Data note:** these are fictional courses and times, not live Carleton University registration data.
