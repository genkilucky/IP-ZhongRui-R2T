# Experiment Design

## Basis From Materials

The TPC current specifications page lists active benchmark specifications and source tools. As of the accessed page, TPC-H is listed as current version 3.0.1 with source tools available.

The R2T paper evaluates two groups of workloads:

- graph pattern counting queries;
- SPJA SQL queries with foreign-key constraints on TPC-H.

For the TPC-H experiments, the paper states that:

- 10 TPC-H benchmark queries were used;
- all `GROUP BY` clauses were removed;
- TPC-H scale factors ranged from `2^-3` to `2^3`;
- `GS_Q` was set to `10^6`;
- default epsilon was `0.8`;
- each experiment was repeated 100 times, with the best 20 and worst 20 error runs removed before averaging.

This repository follows that experimental shape but reduces the query count to 1-2.

## Chosen Dataset

Primary dataset:

- TPC-H

Reason:

- It is directly used in the R2T SQL-query experiments.
- It has a well-known schema with primary-key/foreign-key joins.
- Current TPC-H specification and source tools are linked from the TPC current specifications page.

## Query Selection

Initial query set:

- `Q3-count`
- `Q12-count`

Both are adapted from standard TPC-H query structures. The reproduction removes `GROUP BY`, avoids the initial use of full-join `SUM`, and uses `COUNT(*)` to keep the first implementation focused.

Selection rationale:

- both queries touch meaningful TPC-H foreign-key paths;
- both are easier than full projected SUM queries;
- both can be compared across scale factors;
- both align with the paper's note that group-by is outside their experimental support.

## Privacy and Aggregation Settings

Privacy budgets:

```text
epsilon = 0.2, 0.4, 0.8, 1.6
beta = 0.1
GS_Q = 1_000_000
```

Tau candidates:

```text
2, 4, 8, ..., GS_Q
```

Repeated runs:

- target: 100 trials;
- debug mode: 10 trials;
- error summary: trimmed mean when 100 trials are available.

## Accuracy Metrics

For each query, scale factor, epsilon, and method:

- true answer;
- noisy answer mean;
- absolute error;
- relative error: `abs(noisy - true) / max(abs(true), 1)`;
- trimmed mean relative error;
- standard deviation across trials.

Paper comparison:

- compare order of magnitude, not exact values;
- default comparison point is epsilon `0.8`;
- expected target is that R2T-style adaptive truncation should be much less sensitive to `GS_Q` than naive Laplace.

## Performance Metrics

Measure:

- end-to-end runtime;
- data loading time;
- true query execution time;
- contribution extraction time;
- tau search time;
- trial/noise generation time;
- cache read/write time.

Acceleration variants:

- cold start: no cached contribution table;
- warm start: reuse extracted contribution/contributor table;
- sequential tau scan;
- parallel tau scan;
- early-stop inspired pruning;
- optional solver warm-start if an LP solver is used.

## Baselines

Minimum baselines:

- naive Laplace with `GS_Q`;
- fixed-tau truncation, selecting tau from the same power-of-two grid;
- non-private true answer for reference.

Stretch baselines:

- local-sensitivity inspired heuristic;
- exact LP-based truncation if a suitable open-source solver path is stable enough.

## Risk Control

Known simplifications:

- the full paper implementation uses PostgreSQL and CPLEX;
- this project may use DuckDB and Python for a lighter reproduction;
- exact LP truncation may be replaced by contribution bounding in the first pass;
- only 1-2 queries are required.

Success criterion:

- produce a reproducible, documented run showing R2T-style adaptive truncation has error in the same broad order as the paper's SQL-query findings, with performance measurements for this implementation.

