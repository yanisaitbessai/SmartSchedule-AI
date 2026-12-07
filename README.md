# SmartSchedule AI
# Yanis Ait Bessai
# 101313744

**COMP 3106 Fall 2026 — Individual Project**

Constraint-Based Timetable Generation and Minimum-Disruption Repair.

## Current milestone: Week 4, Step 1 — Interactive Timetable Interface

The project now supports:

- A reproducible synthetic dataset of **20 fictional courses and 49 section options**, including linked lectures, tutorials, and labs.
- Hard-constraint validation for unavailable choices, blocked times, and overlapping meetings.
- Basic backtracking and MRV with forward checking for valid timetable generation.
- Weighted student preference scores for early starts, excessive gaps, and preferred free days.
- Preference-optimized schedule generation over feasible timetables.
- Branch-and-bound minimum-disruption repair, minimizing changed sections first and preference penalties second.
- Repair-versus-regeneration comparisons and automated correctness tests.
- **A Tkinter desktop interface** for selecting courses and preferences, generating a weekly timetable, introducing a disruption, comparing repair and regeneration, and highlighting changed sections.

**Still planned:** reproducible benchmark scenarios and measurements (Week 4, Step 2), then final experiments, charts, project report, and demonstration (Week 5).

## Requirements

- Python 3.10 or newer (developed with Python 3.13).
- Tkinter, included with standard Windows Python installations.
- No third-party Python packages required.

## Launch the interactive interface

Open PowerShell in the project folder and run:

```powershell
py -3 -m smartschedule.gui
```

1. Click 1–8 courses in the list (the first four are selected by default).
2. Choose the earliest preferred start, maximum acceptable gap, and days off.
3. Click **Generate preference-optimized timetable**.
4. Under **Introduce a disruption**, choose a selected section to make unavailable **or** specify a weekday time block.
5. Click **Repair and compare with regeneration**.
6. Switch between **Original**, **Repair**, and **Regeneration** views. Orange outlines indicate changed course selections. The text panel shows penalties, change counts, and assignment attempts.

The UI limits a selection to eight courses to keep exact optimization manageable and match the 4-, 6-, and 8-course experiment sizes. The full dataset still contains 20 courses. If no feasible timetable exists, the UI reports that rather than displaying an invalid result.

**Demo suggestion:** Keep the initial four courses and Friday as the preferred day off. Generate, then make the selected `DEMO002` option unavailable to see the repair-versus-regeneration comparison.

## Run the existing console demonstration and tests

```powershell
py -3 main.py
py -3 -m unittest discover -s tests -v
```

Regenerate the deterministic fictional dataset (seed 3106):

```powershell
py -3 scripts/generate_dataset.py
```

## Main files

- `data/courses.json`: synthetic course section combinations and meeting times
- `scripts/generate_dataset.py`: deterministic dataset generator
- `smartschedule/models.py`: course, meeting, section, and preference models
- `smartschedule/data_loader.py`: catalog loader
- `smartschedule/validation.py`: hard-constraint checks
- `smartschedule/backtracking.py`: baseline backtracking
- `smartschedule/heuristic_search.py`: MRV and forward checking
- `smartschedule/preferences.py`: weighted soft-constraint scoring
- `smartschedule/preference_search.py`: minimum-penalty timetable generator
- `smartschedule/repair.py`: minimum-disruption repair using branch-and-bound
- `smartschedule/weekly_view.py`: display-ready meeting blocks, change flags, and time utilities
- `smartschedule/gui.py`: interactive Tkinter desktop application
- `tests/`: unit tests, including headless weekly-view tests
- `main.py`: original command-line generation and repair comparisons

## Optimization objectives and measurements

**Hard constraints:** one available section option per requested course; linked lecture/tutorial/lab components remain together; no overlapping meeting times or blocked intervals.

**Soft preference penalty (lower is better):** 1 point per minute a meeting starts earlier than the preferred time; 1 point per minute of gap beyond the preferred threshold between consecutive same-day meetings; 180 points per preferred free day containing a class. These are project-defined illustrative weights, not empirically measured preferences.

**Repair objective:** minimize the number of changed course selections first; among equally small repairs, minimize the preference penalty. Regeneration ignores the original selection when optimizing preference cost.

`nodes_explored` reports **attempted section assignments**, rather than the total number of nodes in the search tree. `branches_pruned` counts branch-and-bound cutoff events. Full timing and search-effort measurements across reproducible scenarios are planned next.

## Project milestones

1. Nov. 9–15: dataset, constraints, validator, tests — complete.
2. Nov. 16–22: baseline backtracking, MRV, forward checking, feasible/impossible tests — complete.
3. Nov. 23–29: preference scoring, branch-and-bound repair, regeneration comparison — complete.
4. Nov. 30–Dec. 6: interactive weekly timetable — implemented in Step 1; reproducible benchmarks and initial measurements — Step 2.
5. Dec. 7–11: final experiments and plots, documentation, report, and live demonstration — upcoming.

**Data note:** The catalog contains fictional courses and times, not live Carleton University registration data.
