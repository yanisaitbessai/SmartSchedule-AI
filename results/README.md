# Week 4 benchmark results

Generate these files from the project root:

```powershell
py -3 -m scripts.run_benchmarks
```

- `benchmark_scenarios.json` stores 20 regular seeded instances per 4-, 6-, and 8-course size, and one additional impossible instance at each size, including original timetables and exact disruptions.
- `benchmark_results.csv` has one row per method and test phase; `found=1` means a solution exists, `valid=1` means it meets all hard constraints. A `found=0` impossible case is correctly reported as infeasible.
- `benchmark_summary.csv` aggregates by size, condition, phase and method. Averages for penalty and changed selections exclude unsuccessful solver runs; runtimes and attempted assignments include all runs. Keep impossible cases separate from normal success-rate interpretation.
- `benchmark_environment.json` records the runtime environment and the exact seed used.

Normal scenarios include unavailable-section and blocked-meeting disruptions. `initial` runs have no disruption; `disrupted` runs use the same new constraint for all four methods. The pre-disruption preference-optimized schedule is the common repair comparison reference.

`assignments_attempted` measures **section choices tried**, not every recursive search-tree node. Runtimes are measured in milliseconds with `perf_counter_ns` and can vary even when the scenario seed is unchanged.
