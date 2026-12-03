# R2T paper comparison

Reference: [Dong et al., SIGMOD 2022](https://juanru-fang.github.io/R2T.pdf#page=13), Sections 10.1 and 10.3, Table 5 and Figure 7. Local values are historical SF=1 results at epsilon=0.8 from `results/scalability_accuracy.csv` and `results/q12_scalability_accuracy.csv`.

## Verified order-private Q12 result

Figure 5 (PDF page 10) marks Orders as the primary private relation for Q12, joins it to Lineitem on the order key, and marks no selection attribute. The earlier customer-private reconstruction below is historical and is not the Table 5 workload. Exact author SQL and runtime configuration are not claimed.

Run `python scripts/run_experiment.py --config configs/q12_paper_orders.yaml`. At SF=1, epsilon=0.8, beta=0.1 and GS_Q=10^6, direct SQL and grouped contributions both give 6,001,215. The 100-trial trimmed relative error is 0.01758%, versus 0.0229% in Table 5 (local/published about 0.77). This is same-order agreement for the reconstructed query, not a full-paper reproduction. See `results/q12_paper_orders_*.csv`.

## Same-workload Shifted Inverse comparison

Run `python scripts/run_q12_comparison.py`. Both mechanisms receive the same order contribution vector and use epsilon=0.8, beta=0.1, 100 trials and the same trimming protocol. Shifted Inverse uses Algorithm 2 and the single-owner count reduction from [Fang et al.](https://www.cse.ust.hk/~yike/ShiftedInverse.pdf). Its public output cap is 1,500,000 (fixed SF=1 order capacity) times the R2T public per-order cap of 1,000,000, not an observed maximum. The result is scoped to that declared data universe.

| Method | Trimmed error | Preparation | Mean sampling per trial |
|---|---:|---:|---:|
| R2T | 0.01758% | 48.5 ms | 56 us |
| Shifted Inverse | about 0.0089% | 12.4 ms | 72 us |

The shared contribution and validation query took about 990 ms. Both methods reuse deterministic preparation within the timing run. These single-run timings compare these implementations, not inherent algorithmic speed or paper hardware. See `results/q12_algorithm_comparison.csv` and `results/q12_algorithm_trials.csv`.

| Query label | Paper true answer | Local true answer | Paper R2T error | Local R2T error | Local / paper |
|---|---:|---:|---:|---:|---:|
| Q3 | ~2,890,000 | 30,519 | 0.254% | 7.25% | ~28.5x |
| Q12 | ~6,000,000 | 30,988 | 0.0229% | 1.53% | ~67x |

Both protocols use 100 trials, discard the 20 smallest and 20 largest errors, and average the remaining 60. The reference setup uses epsilon=0.8, beta=0.1, and GS_Q=10^6. The large differences in true answers establish that the workloads do not match. The local queries are COUNT adaptations with filters; local Q3 protects customers and local Q12 protects orders. A shared query name does not establish identical predicates, privacy units, or truncation. These ratios are descriptive, not evidence of matching the paper's order of magnitude on aligned workloads.

Local performance is documented in [the optimization report](performance_optimization.md). Indexed R2T timing measures only mechanism computation; it is not comparable to the paper's PostgreSQL/CPLEX timings as an end-to-end speedup.

## Remaining acceptance check

### SF=1 Q12 reconstruction check (2026-12-03)

The [Shifted Inverse paper](https://juanru-fang.github.io/ShiftedInverse.pdf), Section 6.1, explicitly describes its Q12 as counting lineitems with customers as users. We used that description to reconstruct a candidate for the earlier R2T workload. The exact SIGMOD 2022 SQL and privacy unit have not been independently verified. The public PMSJA repository is an artifact for a different paper and was not used as evidence of the original SQL.

The reconstruction joins `lineitem` to `orders` to `customer`, with no date or shipping-mode predicates. DuckDB 1.4.5 generated SF=1 on Windows. The diagnostic SQL is `queries/tpch/q12_customer_reconstructed.sql`.

| Direct COUNT | Contribution sum | Contributing customers | Observed maximum | Paper Table 5 rounded count |
|---:|---:|---:|---:|---:|
| 6,001,215 | 6,001,215 | 99,996 | 178 | ~6,000,000 |

The count matches the published precision and the contribution invariant passes. The observed maximum is diagnostic, not a public sensitivity bound. Count agreement alone does not establish an identical workload.

### Seeded accuracy run

Run `python scripts/run_experiment.py --config configs/q12_customer_reconstructed.yaml`. At SF=1, epsilon=0.8, beta=0.1 and GS_Q=10^6, the 100-trial trimmed relative error was **0.5750%** (global-sensitivity Laplace: **19.21%**). The paper reports **0.0229%**, making this reconstruction about **25.1x** higher, not within a factor of ten. The original SIGMOD 2022 SQL and mechanism configuration remain unverified.

In 92 of 100 trials the winner was tau=256. At this threshold all contributions are retained (observed maximum 178), but the configured 20-candidate correction alone subtracts about 33,909, or 0.565% of the true count. This accounts for the typical error in our run; it does not establish what caused the paper's lower error. Next audit the paper's truncation variant, candidate grid and correction before changing any settings.

On Windows the contribution/validation SQL took 290 ms with an existing database; the sequential mechanism averaged 3.27 ms per trial. These are separate stage timings, not a speedup against the published system. CSVs are under `results/q12_customer_*.csv`.

Recover one author workload's SQL or reconstruct it from the paper with explicitly documented assumptions. Verify its direct COUNT against the paper's rounded true answer and its protected entity against Figure 5. Then run 100 seeded synthetic-data trials with matching parameters, record the trimmed relative error and timings, and report the magnitude difference. Do not tune the threshold grid or choose a seed to hit a published number. LS need not be implemented to compare local R2T against published R2T.

The comparison above uses the same order-private workload for both methods. The historical customer-private results are not used as evidence for either comparison.
