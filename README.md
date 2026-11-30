# SmartSchedule AI
# Yanis Ait Bessai
# 101313744

**COMP 3106 Fall 2026 — Individual Project**

Constraint-Based Timetable Generation and Minimum-Disruption Repair.

## Current milestone: Week 3 complete — Preference Scoring and Timetable Repair

The project currently supports:

- A reproducible synthetic dataset of **20 fictional courses and 49 section combinations**, including linked lectures, tutorials, and labs.
- Hard-constraint validation: one available section combination per requested course, no overlapping classes, and no conflicts with blocked times.
- Basic chronological backtracking as the generation baseline.
- MRV (minimum remaining values) and forward checking for more efficient search.
- Weighted student preference scoring for early starts, long gaps, and missing preferred free days.
- Preference-optimized generation: find a feasible timetable with the minimum weighted penalty.
- **Minimum-disruption repair with branch-and-bound**, after a section becomes unavailable or a time block is introduced.
- **Repair-versus-regeneration comparison** using the same hard constraints and preferences, counting changed course selections, preference penalties, and attempted assignments.
- Unit tests for feasible and impossible instances, optimality, linked meetings, and disruption scenarios.

**Not implemented yet:** the interactive weekly timetable interface and full reproducible benchmark experiments (Weeks 4–5).

## Requirements and run commands

Python 3.10 or newer. No third-party Python packages required for this milestone.

From the project folder:

```powershell
py -3 -m unittest discover -s tests -v
py -3 main.py
```

To regenerate the synthetic catalog with fixed seed 3106:

```powershell
py -3 scripts/generate_dataset.py
```

## Main files

- `data/courses.json`: synthetic course/section meeting times
- `scripts/generate_dataset.py`: deterministic dataset generator
- `smartschedule/models.py`: Course, SectionOption, Meeting, Preferences
- `smartschedule/data_loader.py`: dataset loading and checks
- `smartschedule/validation.py`: hard-constraint validation
- `smartschedule/backtracking.py`: baseline backtracking search
- `smartschedule/heuristic_search.py`: MRV and forward checking
- `smartschedule/preferences.py`: weighted soft-constraint scoring
- `smartschedule/preference_search.py`: minimum-preference-penalty generation
- `smartschedule/repair.py`: branch-and-bound minimum-disruption repair
- `tests/`: unit tests for validation, generation, preference scoring, and repair
- `main.py`: console demonstrations, including repair-versus-regeneration comparison

## Hard and soft constraints

**Hard constraints:** Each requested course gets exactly one available section option. Linked lecture/tutorial/lab meetings remain together. Timetables cannot include overlapping meetings or any blocked times. Adjacent classes are allowed.

**Soft preferences** are scored as penalties (lower is better):

- **Early starts:** 1 point per minute a meeting starts before 10:00 AM by default.
- **Long gaps:** 1 point per minute beyond the preferred maximum 60-minute gap between consecutive meetings on the same day.
- **Lost free days:** 180 points per preferred day off containing any meeting.

These project-defined weights can be changed with `PreferenceWeights`; they are not claimed to be empirically validated preferences.

## Minimum-disruption repair

`repair_timetable` takes an original valid schedule and a newly introduced disruption (unavailable sections or blocked meeting times). It finds a valid replacement using **two objectives in priority order**:

1. **Minimize the number of changed course selections.**
2. **Among repairs with the fewest changes, minimize the weighted preference penalty.**

The solver uses MRV to choose a course, tries original section choices first, and uses forward checking to remove future conflicts. Branch-and-bound prunes branches when a lower bound on unavoidable section changes exceeds the best known repair, or when an equal-change branch cannot improve the preference cost. The preference-cost lower bound includes only unavoidable early-start and occupied-free-day penalties; gaps are excluded because future meetings could fill them.

For a fair comparison, **regeneration** uses `solve_preferred_schedule` with the same disrupted constraints and preferences, but does **not** consider the original section assignments. This means regeneration may achieve a lower preference penalty while changing more selections. Neither approach is guaranteed to require fewer assignment attempts on every instance.

**Metrics:** `nodes_explored` counts attempted section assignments (not all search-tree nodes); `branches_pruned` counts search cutoffs due to branch-and-bound objective bounds; `changed_courses` counts requested courses that have a different selected section combination.

## Milestones

1. Nov. 9–15: repository, synthetic dataset, models, constraints, validator, and tests — complete.
2. Nov. 16–22: backtracking, MRV, forward checking, feasible/impossible tests — complete.
3. Nov. 23–29: preference scoring, branch-and-bound minimum-change repair, regeneration comparison — complete.
4. Nov. 30–Dec. 6: interactive timetable view, reproducible benchmark scenarios, initial measurements — next.
5. Dec. 7–11: complete experiments, plots, final report, documentation, demo rehearsal.

**Data note:** These are fictional courses and meeting times, not live Carleton University registration data.
