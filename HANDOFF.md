# IP-ZhongRui-R2T Project Handoff

Last updated: 2026-08-12

## 1. Project Summary

This project is a lightweight reproduction of:

- **R2T: Instance-optimal Truncation for Differentially Private Query Evaluation with Foreign Keys**
- Planned next-stage extension: **Shifted Inverse: A General Mechanism for Monotonic Functions under User Differential Privacy**

The current implementation studies user-level differential privacy for TPC-H
join queries. It protects a private entity such as a customer or an order,
limits high per-entity contributions through R2T truncation, adds calibrated
Laplace noise, and measures accuracy and performance.

Public repository:

https://github.com/genkilucky/IP-ZhongRui-R2T

Latest handoff commit before this document:

```text
c345617 perf: benchmark R2T acceleration strategies
```

## 2. Current Completion Status

The original lightweight reproduction target is approximately 75% complete.
Relative to the entire R2T paper, the reproduction covers roughly 30-40%.

Implemented:

- End-to-end DuckDB + TPC-H data pipeline.
- R2T equations (7)-(8) for self-join-free COUNT queries.
- Paper-supported naive truncation for self-join-free queries.
- Two adapted TPC-H queries:
  - `Q3-count`: `customer -> orders -> lineitem`, protects customers.
  - `Q12-count`: `orders -> lineitem`, protects orders.
- TPC-H scale factors `0.125`, `0.25`, `0.5`, and `1.0`.
- Privacy budgets `epsilon = 0.2, 0.4, 0.8, 1.6`.
- `beta = 0.1`, `GS_Q = 1,000,000`.
- 100 repeated trials per query/scale/epsilon combination.
- Paper-style trimmed mean: remove best 20 and worst 20 errors.
- Naive global-sensitivity Laplace baseline.
- Accuracy, scalability, and runtime reports.
- Contribution cache, prefix-indexed tau, and parallel-tau benchmarks.
- Automated correctness and implementation-equivalence tests.

Not yet implemented:

- Local-sensitivity baseline used in the R2T paper.
- LP-based truncation for self-joins/projections/general SPJA queries.
- PostgreSQL + CPLEX architecture.
- SUM, projection, graph-pattern workloads, and all ten paper queries.
- TPC-H scale factors `2`, `4`, and `8`.
- Paper-level early stopping for competing LP solvers.
- Shifted Inverse implementation and direct comparison with R2T.

## 3. Key Experimental Results

### Accuracy at epsilon 0.8

Trimmed mean relative error over 100 trials:

| Scale factor | Q3-count R2T | Q12-count R2T |
|---:|---:|---:|
| 0.125 | 39.66% | 7.59% |
| 0.25 | 23.79% | 4.30% |
| 0.5 | 14.48% | 2.56% |
| 1.0 | 7.25% | 1.53% |

Interpretation:

- Query answers grow with the dataset scale.
- Maximum per-customer contribution for Q3 stays around `15-26`.
- Maximum per-order contribution for Q12 stays around `3-4`.
- Relative error decreases because the query answer grows while private-entity
  contribution remains relatively stable.
- Q12 is more accurate because each protected order contributes fewer rows than
  each protected customer in Q3.

At scale 1 and epsilon 0.8:

- Q3 true answer: `30,519`; R2T trimmed error: `7.25%`.
- Q12 true answer: `30,988`; R2T trimmed error: `1.53%`.
- Naive Laplace using `GS_Q=10^6` has errors around `2,900%`, so it is not useful
  at these query-result sizes.

### Performance Optimization

At TPC-H scale 1:

| Query | Sequential tau | Indexed tau | Indexed speedup | Parallel tau |
|---|---:|---:|---:|---:|
| Q3 | 0.148 ms | 0.016 ms | 9.18x | 0.457 ms |
| Q12 | 0.322 ms | 0.016 ms | 20.54x | 0.519 ms |

Contribution cache versus rerunning the database query:

- Q3: approximately `411x` faster cache load.
- Q12: approximately `367x` faster cache load.
- Full warm pipeline speedup is approximately `233x` for Q3 and `168x` for Q12.

Engineering decision:

- Keep contribution cache and prefix indexing.
- Do not use parallel tau by default; thread overhead makes it slower.
- Early stop is postponed until LP-based workloads exist.

## 4. Repository Guide

```text
configs/                         Experiment configurations
docs/                            Experiment design and result reports
queries/tpch/                    Adapted Q3 and Q12 SQL
results/                         Committed CSV results
scripts/run_experiment.py        Single-scale smoke experiment
scripts/run_scalability.py       Multi-scale Q3 or Q12 experiment
scripts/run_performance.py       Cache/index/parallel benchmark
src/r2t_repro/r2t.py             R2T mechanisms and accelerations
src/r2t_repro/tpch.py            TPC-H generation and contributions
src/r2t_repro/experiment.py      Shared experiment runner
tests/                           Correctness/equivalence tests
```

Important reports:

- `docs/smoke_result.md`
- `docs/scalability_result.md`
- `docs/q12_result.md`
- `docs/performance_optimization.md`

Important result files:

- `results/scalability_accuracy.csv`
- `results/q12_scalability_accuracy.csv`
- `results/optimization_performance.csv`

## 5. Restore on a New Computer

Prerequisites:

- Git
- Python 3.9 or newer
- Internet access for the first dependency and DuckDB extension download
- GitHub access to `genkilucky/IP-ZhongRui-R2T`

Clone and set up:

```bash
git clone https://github.com/genkilucky/IP-ZhongRui-R2T.git
cd IP-ZhongRui-R2T

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pytest
pytest -q
```

Expected test status at handoff: `7 passed`.

Run the experiments:

```bash
# Small smoke run; generates TPC-H SF 0.125 on first use
python scripts/run_experiment.py --config configs/smoke.yaml

# Q3: four scale factors x four epsilons x 100 trials
python scripts/run_scalability.py --config configs/scalability.yaml

# Q12: four scale factors x four epsilons x 100 trials
python scripts/run_scalability.py --config configs/q12_scalability.yaml

# Performance optimization benchmark at SF 1.0
python scripts/run_performance.py --config configs/performance.yaml
```

Notes:

- Generated databases and contribution caches are intentionally ignored by Git
  under `data/`. They will be regenerated on the new computer.
- Committed CSV results remain available without rerunning the experiments.
- DuckDB's TPC-H extension is downloaded on first use.
- Exact timing results will vary by computer; accuracy is deterministic because
  experiment seeds are fixed in the YAML configs.

## 6. Research Papers and External References

R2T paper:

- Title: *R2T: Instance-optimal Truncation for Differentially Private Query
  Evaluation with Foreign Keys*
- The previous computer stored it locally as `R2T.pdf`; this local path will not
  transfer automatically. Obtain the paper again and keep it outside the repo or
  add a lawful source link to the documentation.

Shifted Inverse paper:

- Title: *Shifted Inverse: A General Mechanism for Monotonic Functions under
  User Differential Privacy*
- URL: https://www.cse.ust.hk/~yike/ShiftedInverse.pdf

TPC specifications:

- https://www.tpc.org/tpc_documents_current_versions/current_specifications5.asp

## 7. Recommended Next-Term Work

The most valuable next step is to extend the project from an R2T-only
reproduction into an R2T versus Shifted Inverse study.

Suggested order:

1. Re-read the Shifted Inverse definitions of user-DP, down-neighborhood
   optimality, and the mechanism in Section 4.
2. Implement the polynomial-time Shifted Inverse sum/count case first.
3. Align privacy units with the current queries. Note that the Shifted Inverse
   paper's Q12 treats customers as users, while the current adapted Q12 protects
   orders. Add a customer-private Q12 variant for a fair comparison.
4. Compare Shifted Inverse and R2T on the same TPC-H datasets, user definitions,
   epsilon values, random-trial protocol, and error metric.
5. Extend to one additional monotonic function, preferably distinct count or
   k-selection, where Shifted Inverse is more general than the current R2T path.
6. Add stronger baselines such as the paper's LS baseline or fixed/oracle tau.
7. Only then consider LP-based general queries, larger scales, and early stop.

Important research caution:

- Do not claim exact reproduction of the R2T paper's Table 5 yet. The current
  baseline is naive global-sensitivity Laplace, not the paper's LS baseline.
- Do not compare Q12 results across papers unless the protected user/entity and
  query definition are identical.
- Preserve the distinction between the paper-supported self-join-free naive
  truncation and the LP-based mechanism required for more general queries.

## 8. Suggested Prompt for the New Codex Account

Paste the following after cloning the repository and opening it as the workspace:

```text
I am continuing the IP-ZhongRui-R2T research project from another Codex account.
Read HANDOFF.md, README.md, docs/experiment_design.md, and the existing result
reports. Inspect the current code and git history before making changes.

The current repository reproduces R2T for self-join-free TPC-H Q3-count and
Q12-count queries, including scalability, privacy-budget, and performance
experiments. All existing results and tests must remain reproducible.

The next research goal is to implement the polynomial-time Shifted Inverse
sum/count mechanism and compare it fairly with R2T using identical TPC-H query
definitions, privacy units, epsilon values, scales, seeds, trial counts, and
trimmed-error reporting. First produce a concrete implementation plan grounded
in the Shifted Inverse paper, identify any mismatch in the current Q12 privacy
unit, then implement a minimal end-to-end comparison without overstating paper
reproduction claims. Run tests and commit results in small, clear milestones.
```

## 9. Git and Ownership Notes

Current remote:

```text
origin  git@github.com:genkilucky/IP-ZhongRui-R2T.git
```

On the new computer, HTTPS cloning is simplest. Configure Git identity before
committing:

```bash
git config user.name "YOUR NAME"
git config user.email "YOUR EMAIL"
```

If the GitHub account is also changing, grant the new account collaborator
access or transfer the repository before expecting pushes to succeed. Verify
with:

```bash
git remote -v
git status
git log --oneline -5
```

End of handoff.
