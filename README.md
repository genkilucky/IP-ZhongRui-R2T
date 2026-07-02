# IP-ZhongRui-R2T

Lightweight reproduction plan for **R2T: Instance-optimal Truncation for Differentially Private Query Evaluation with Foreign Keys**.

This repository is scoped as a 1-month reproduction project, not a deep research extension. The goal is to reproduce the core behavior of R2T on a small number of TPC-H style SQL queries and report:

- accuracy under several privacy budgets, with noisy error-rate comparison to the paper at roughly the same order of magnitude;
- performance of this implementation, including simple acceleration experiments such as warm/cold start, LP caching, parallel tau trials, and early stop.

## Sources

- R2T paper: local file `/Users/rui.zhong/Desktop/R2T project/R2T.pdf`
- TPC current specifications and tools page: https://www.tpc.org/tpc_documents_current_versions/current_specifications5.asp
- TPC-H current version on the TPC page: 3.0.1, with source tools available from the same page.

## Project Scope

### Dataset

Use **TPC-H** as the first dataset target because the R2T paper evaluates SPJA queries on TPC-H and the TPC page provides current TPC-H specification/source tooling.

Planned scale factors:

- `0.125`, `0.25`, `0.5`, `1`
- optional stretch: `2`, if runtime is still manageable

The data generator path is intentionally isolated behind scripts so we can use the official TPC-H generator when available, or DuckDB-compatible generated data during local development.

### Query Choice

Choose **1-2 TPC-H queries**.

Rules for this reproduction:

- drop all `GROUP BY` clauses, matching the R2T paper setup;
- avoid full-join `SUM` cases for the first pass, per project requirement;
- prefer count-style or bounded-expression aggregation variants;
- keep primary private relation choices explicit, usually `customer` and/or `supplier`.

Initial candidates:

- `Q3-count`: adapted from TPC-H Q3 structure, with `GROUP BY` removed and aggregation changed to `COUNT(*)`.
- `Q12-count`: adapted from TPC-H Q12 structure, with `GROUP BY` removed and aggregation changed to `COUNT(*)`.

Optional stretch:

- `Q20-lite`: only if the first two queries and data generation are stable.

### Privacy Settings

Run many aggregate results over multiple privacy budgets:

- epsilon: `0.2`, `0.4`, `0.8`, `1.6`
- beta: `0.1`
- public global sensitivity cap: start with `GS_Q = 1e6`, matching the paper's TPC-H setup
- tau candidates: powers of two `{2, 4, 8, ..., GS_Q}`

### Outputs

The final report should include:

- true query answer;
- noisy answer;
- absolute error;
- relative error;
- trimmed mean error over repeated runs;
- comparison against paper-level expectations;
- wall-clock runtime;
- cold-start vs warm-start runtime;
- runtime with/without acceleration options.

## Repository Layout

```text
configs/             Experiment configs.
docs/                Plan and design notes.
queries/tpch/        Query variants used in the reproduction.
scripts/             Data generation and experiment entrypoints.
src/r2t_repro/       Reproduction implementation skeleton.
results/             Placeholder for generated results.
```

## Quick Start

This is currently a planning scaffold. Implementation will be added in weekly milestones.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## One-Month Target

By the end of the month, the repository should contain a runnable reproduction pipeline:

1. generate/load TPC-H data;
2. execute 1-2 selected no-group-by query variants;
3. compute R2T-style noisy answers over multiple epsilons;
4. compare accuracy against baselines and paper-level expectations;
5. benchmark runtime and simple acceleration methods.

