# 1-Month Weekly Plan

This project is scoped for a lightweight reproduction. The main goal is to demonstrate the R2T idea on TPC-H style SPJA queries, not to rebuild the full PostgreSQL + CPLEX system from the paper.

## Week 1: Scope, Data, and Query Freeze

Goals:

- confirm TPC-H as the dataset target;
- set up repository, Python environment, and data generation workflow;
- choose 1-2 query variants;
- remove `GROUP BY` and avoid first-pass full-join `SUM` queries;
- define experiment metrics and output tables.

Tasks:

- Read R2T sections on system implementation and TPC-H experiments.
- Download or document the official TPC-H tools path from the TPC current specs page.
- Add scripts for generating/loading TPC-H data at small scale factors.
- Implement query files for:
  - `Q3-count`
  - `Q12-count`
- Record primary private relation choices and join paths.
- Produce a dry-run table with true answers only.

Deliverables:

- `docs/experiment_design.md`
- `queries/tpch/q3_count.sql`
- `queries/tpch/q12_count.sql`
- `scripts/generate_tpch.sh`
- initial true-answer CSV for at least one scale factor

## Week 2: R2T Core Reproduction

Goals:

- implement the lightweight R2T pipeline;
- support multiple privacy budgets;
- produce noisy answers and error rates.

Tasks:

- Implement tau grid `{2, 4, 8, ..., GS_Q}`.
- Implement Laplace noise and repeated trials.
- Implement a first valid truncation approximation:
  - start with contribution bounding by primary private relation;
  - keep LP-based exact truncation as stretch if time allows.
- Add baselines:
  - naive Laplace with `GS_Q`;
  - fixed-tau truncation over the same tau grid;
  - optional local-sensitivity inspired heuristic.
- Run 100 trials where feasible; use fewer for debugging.
- Report trimmed mean error similarly to the paper: drop best 20 and worst 20 out of 100 runs when using 100 trials.

Deliverables:

- `src/r2t_repro/`
- `scripts/run_experiment.py`
- `results/week2_accuracy.csv`
- short notes on whether errors are within the expected order of magnitude

## Week 3: Performance and Acceleration

Goals:

- measure how fast this implementation is;
- try simple speedups;
- separate cold-start and warm-start costs.

Tasks:

- Add timing instrumentation:
  - data load time;
  - query execution time;
  - contribution extraction time;
  - tau search time;
  - noise/trial loop time.
- Compare:
  - cold start: fresh process and no cached contribution table;
  - warm start: cached extracted contribution table;
  - sequential tau trials;
  - parallel tau trials;
  - early-stop inspired pruning.
- Record runtime by scale factor and query.

Deliverables:

- `results/week3_performance.csv`
- performance summary table
- decision on which acceleration is worth keeping

## Week 4: Paper Comparison and Final Report

Goals:

- polish the reproduction;
- compare accuracy/performance to the paper at the correct level of detail;
- produce a final report and runnable commands.

Tasks:

- Run final experiments for:
  - selected query or queries;
  - scale factors `0.125`, `0.25`, `0.5`, `1`;
  - epsilons `0.2`, `0.4`, `0.8`, `1.6`.
- Compare against paper expectations:
  - paper uses TPC-H scale factors from `2^-3` to `2^3`;
  - paper sets `GS_Q = 10^6` for TPC-H;
  - paper default epsilon is `0.8`;
  - paper removes all group-by clauses;
  - paper reports R2T order-of-magnitude utility improvements over LS on SQL queries.
- Prepare plots:
  - relative error vs epsilon;
  - relative error vs scale;
  - runtime vs scale;
  - cold vs warm runtime.
- Write final limitations:
  - exact LP/CPLEX reproduction may be replaced by contribution-bounding approximation unless implemented;
  - query set is intentionally small;
  - results aim for order-of-magnitude similarity, not exact numerical matching.

Deliverables:

- `docs/final_report.md`
- `results/final_accuracy.csv`
- `results/final_performance.csv`
- reproducible command list in README

