# Q3 Scalability Result

Run date: 2026-08-06

## Goal

This experiment keeps the query, privacy settings, tau grid, and random seed
fixed while increasing the TPC-H scale factor. It tests whether R2T's absolute
privacy cost grows more slowly than the query result, causing relative error
to improve on larger datasets.

Each scale and epsilon combination uses 100 trials. Accuracy is reported as a
trimmed mean after removing the best 20 and worst 20 relative errors, following
the paper's experimental reporting method.

## Dataset

| Scale factor | Customer rows | Order rows | Lineitem rows | Q3-count | Contributing customers | Maximum contribution |
|---:|---:|---:|---:|---:|---:|---:|
| 0.125 | 18,750 | 187,500 | 750,594 | 3,944 | 1,127 | 15 |
| 0.25 | 37,500 | 375,000 | 1,499,579 | 7,816 | 2,200 | 15 |
| 0.5 | 75,000 | 750,000 | 2,999,671 | 15,628 | 4,312 | 26 |
| 1.0 | 150,000 | 1,500,000 | 6,001,215 | 30,519 | 8,643 | 20 |

For every scale, the direct SQL result exactly matches the sum of extracted
per-customer contributions.

The query answer grows from 3,944 to 30,519, while the maximum contribution
stays in a narrow range from 15 to 26. This is the structural reason that R2T's
relative accuracy improves with scale.

## R2T Accuracy

| Scale factor | Epsilon 0.2 | Epsilon 0.4 | Epsilon 0.8 | Epsilon 1.6 |
|---:|---:|---:|---:|---:|
| 0.125 | 98.61% | 65.07% | 39.66% | 24.72% |
| 0.25 | 65.12% | 38.17% | 23.79% | 13.51% |
| 0.5 | 41.04% | 26.95% | 14.48% | 7.82% |
| 1.0 | 25.33% | 14.21% | 7.25% | 3.85% |

Two expected trends are visible:

1. At every data scale, increasing epsilon reduces relative error.
2. At every epsilon, increasing the dataset scale reduces relative error.

At the paper's default epsilon of `0.8`, the trimmed relative error falls from
`39.66%` to `7.25%` as scale grows from `0.125` to `1.0`.

## Baseline Comparison at Epsilon 0.8

| Scale factor | R2T | Naive Laplace with `GS_Q=10^6` |
|---:|---:|---:|
| 0.125 | 39.66% | 22,944.10% |
| 0.25 | 23.79% | 11,577.73% |
| 0.5 | 14.48% | 5,790.35% |
| 1.0 | 7.25% | 2,965.09% |

The conservative global-sensitivity baseline remains unusable at these scales.
This comparison demonstrates why adaptive truncation is useful, but should not
be interpreted as a complete comparison with all baselines in the paper.

## Performance

| Scale factor | First data generation | Contribution query | R2T per trial at epsilon 0.8 |
|---:|---:|---:|---:|
| 0.125 | reused | 10.2 ms | 0.052 ms |
| 0.25 | 1.81 s | 7.5 ms | 0.060 ms |
| 0.5 | 3.63 s | 10.3 ms | 0.091 ms |
| 1.0 | 5.26 s | 25.2 ms | 0.147 ms |

The current self-join-free mechanism is fast because it operates on one
contribution value per participating customer. Runtime rises with the number
of contributors, but remains below one millisecond per trial at scale 1.

## Conclusion

The scalability hypothesis is supported for this workload: the query result
increases almost linearly with TPC-H scale, maximum customer contribution stays
small, and R2T relative error decreases substantially.

This result is still for the adapted `Q3-count`, not the full TPC-H Q3 SUM
query or the paper's LP-based general SPJA implementation. The next step is to
add a second query (`Q12-count`) so that the result is not dependent on one join
shape and one choice of primary private relation.
