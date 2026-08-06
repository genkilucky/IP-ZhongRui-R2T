# Q12-count Result

Run date: 2026-08-06

## Query and Privacy Unit

`Q12-count` joins `orders` to `lineitem`, applies the standard Q12 shipping
date and ship-mode predicates, removes the original grouped conditional SUMs,
and returns one COUNT result.

The primary private relation is `orders`. Each order's contribution is the
number of matching lineitems. The query is self-join-free, so it uses the same
paper-supported naive truncation and R2T equations as Q3-count.

## Dataset and Contribution Check

| Scale factor | Orders | Lineitems | Q12-count | Contributing orders | Maximum order contribution |
|---:|---:|---:|---:|---:|---:|
| 0.125 | 187,500 | 750,594 | 3,919 | 3,664 | 3 |
| 0.25 | 375,000 | 1,499,579 | 7,765 | 7,276 | 3 |
| 0.5 | 750,000 | 2,999,671 | 15,571 | 14,609 | 4 |
| 1.0 | 1,500,000 | 6,001,215 | 30,988 | 29,099 | 4 |

At every scale, the direct SQL COUNT exactly equals the sum of extracted
per-order contributions.

## R2T Accuracy

The table reports trimmed mean relative error over 100 trials after removing
the best 20 and worst 20 errors.

| Scale factor | Epsilon 0.2 | Epsilon 0.4 | Epsilon 0.8 | Epsilon 1.6 |
|---:|---:|---:|---:|---:|
| 0.125 | 27.72% | 14.20% | 7.59% | 4.10% |
| 0.25 | 14.48% | 7.64% | 4.30% | 2.53% |
| 0.5 | 7.66% | 4.22% | 2.56% | 1.55% |
| 1.0 | 4.20% | 2.46% | 1.53% | 0.83% |

As with Q3, error decreases both when epsilon increases and when the dataset
grows. At the paper's default epsilon of `0.8`, error falls from `7.59%` at
scale `0.125` to `1.53%` at scale `1.0`.

## Q3 versus Q12 at Epsilon 0.8

| Scale factor | Q3-count R2T error | Q12-count R2T error |
|---:|---:|---:|
| 0.125 | 39.66% | 7.59% |
| 0.25 | 23.79% | 4.30% |
| 0.5 | 14.48% | 2.56% |
| 1.0 | 7.25% | 1.53% |

The true answers of Q3 and Q12 are similar at each scale, but Q12 is much more
accurate. The main difference is contribution size:

- Q3 protects customers, whose maximum contribution is between 15 and 26.
- Q12 protects orders, whose maximum contribution is between 3 and 4.

Smaller per-private-tuple contributions allow useful low tau values, reducing
both truncation cost and the amount of Laplace noise. This demonstrates that
R2T accuracy depends on contribution structure, not only database size.

## Baseline at Epsilon 0.8

| Scale factor | R2T | Naive Laplace with `GS_Q=10^6` |
|---:|---:|---:|
| 0.125 | 7.59% | 23,090.47% |
| 0.25 | 4.30% | 11,653.77% |
| 0.5 | 2.56% | 5,811.54% |
| 1.0 | 1.53% | 2,920.21% |

The conservative global-sensitivity baseline remains unusable because its
noise scale is much larger than the query answer.

## Performance

The TPC-H databases were reused from the Q3 experiment, so these are warm data
loads rather than first-generation timings.

| Scale factor | Contribution query | R2T per trial at epsilon 0.8 |
|---:|---:|---:|
| 0.125 | 9.6 ms | 0.070 ms |
| 0.25 | 13.2 ms | 0.109 ms |
| 0.5 | 20.2 ms | 0.178 ms |
| 1.0 | 39.3 ms | 0.330 ms |

Q12's R2T step is slightly slower than Q3 because many more private tuples
contribute: 29,099 orders versus 8,643 customers at scale 1. It remains well
below one millisecond per trial.

## Conclusion

The second query confirms that the pipeline is not specific to one SQL join
shape. It also gives a clearer accuracy result than Q3: low order-level
contributions let R2T achieve `1.53%` trimmed relative error at scale 1 and
epsilon 0.8.
