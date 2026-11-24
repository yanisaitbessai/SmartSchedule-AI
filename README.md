# SmartSchedule AI
# Yanis Ait Bessai
# 101313744

**COMP 3106 Fall 2026 — Individual Project**

Constraint-Based Timetable Generation and Minimum-Disruption Repair.

## Current milestone (Week 2 complete): Backtracking, MRV, and Forward Checking

The project now includes:

- A reproducible synthetic catalog of **20 fictional courses** and **49 section options**.
- Course and meeting data models, including linked lectures, tutorials, and labs.
- Hard-constraint validation for required course selections, overlapping times, unavailable sections, and blocked times.
- **Basic backtracking** that finds a valid timetable or reports that no solution exists.
- **Minimum Remaining Values (MRV)** to select the course with the fewest remaining choices.
- **Forward checking** to remove incompatible choices after an assignment and detect dead ends early.
- Search-node counting for comparison between the two search methods.
- Unit tests covering scheduling constraints, feasible and impossible cases, and heuristic search.
- A console demonstration comparing both methods on the same scheduling scenario.

**Not implemented yet:** student preference scoring, branch-and-bound schedule repair, the graphical interface, and full benchmark experiments. These are planned for later milestones.

## Requirements

- Python 3.10 or newer
- No external Python packages required yet

## Run

From the project folder:

```powershell
py -3 -m unittest discover -s tests -v
py -3 main.py
```

To regenerate the same synthetic course dataset (seed 3106):

```powershell
py -3 scripts/generate_dataset.py
```

## Key files

- `data/courses.json`: fictional course sections and meeting times
- `scripts/generate_dataset.py`: reproducible dataset generator
- `smartschedule/models.py`: Meeting, SectionOption, Course, Preferences
- `smartschedule/data_loader.py`: JSON dataset loader
- `smartschedule/validation.py`: hard-constraint checks
- `smartschedule/backtracking.py`: baseline chronological backtracking and node count
- `smartschedule/heuristic_search.py`: MRV and forward checking
- `tests/test_validation.py`: hard-constraint unit tests
- `tests/test_backtracking.py`: baseline search unit tests
- `tests/test_heuristic_search.py`: heuristic search and algorithm comparison tests
- `main.py`: command-line comparison of both solvers

## Constraint definitions

**Hard constraints:** one available section combination for every requested course; linked lecture/tutorial/lab meetings remain together; no time overlap with other classes or blocked times. Adjacent meetings do not conflict.

**Soft preferences (planned):** avoid early classes, reduce long gaps, and preserve chosen free days. Preference scoring is part of the next milestone, not the current solver.

## Search algorithms

1. **Basic backtracking:** process the courses in the requested order and try their sections. When a choice conflicts, try another option or backtrack.
2. **MRV + forward checking:** choose the remaining course with the fewest legal options. After selecting a section, remove conflicting options from the other courses. If any remaining course has no options, backtrack immediately.

Both methods count attempted section assignments as `nodes_explored`. The enhanced method is designed to reduce unnecessary search, but it is not guaranteed to explore fewer nodes on every single input. Full controlled benchmarks are planned for Week 4 and Week 5.

## Planned milestones

1. Nov. 9–15: repository, dataset, course models, constraints, validation, and tests — completed.
2. Nov. 16–22: baseline backtracking, MRV, forward checking, feasible/impossible tests — completed.
3. Nov. 23–29: preference scoring, minimum-change branch-and-bound repair, regeneration comparison — next.
4. Nov. 30–Dec. 6: simple interactive timetable view and reproducible benchmarks.
5. Dec. 7–11: full experiments, charts, report, documentation, demonstration.

**Data note:** The dataset contains fictional courses and times, not live Carleton University registration data.
