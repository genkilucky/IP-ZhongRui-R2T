# Performance Optimization Result

Run date: 2026-08-06

## Goal and Setup

This benchmark measures practical acceleration options for the implemented
self-join-free R2T path. It uses TPC-H scale `1.0`, epsilon `0.8`, beta `0.1`,
and `GS_Q=10^6` for both Q3-count and Q12-count.

Mechanism timings use 1,000 iterations. Cache loading and contribution-index
construction use 100 iterations. A four-worker thread pool is reused across
parallel-tau trials.

Before timing, indexed and parallel variants are checked against the sequential
implementation for 20 deterministic seeds. The complete test suite also checks
exact equality of answer, selected tau, and truncated answer.

## Input and Cache Performance

| Query | Private tuples | Database contribution query | Cache write | Warm cache load | Cache-load speedup |
|---|---:|---:|---:|---:|---:|
| Q3-count | 8,643 | 31.44 ms | 0.419 ms | 0.077 ms | 410.9x |
| Q12-count | 29,099 | 33.09 ms | 0.830 ms | 0.090 ms | 366.7x |

The cache files are small: approximately 68 KB for Q3 and 227 KB for Q12.
They are stored under the ignored `data/` directory and can be regenerated.

These cache timings are warm filesystem timings, not first-ever disk reads.
For reference, the earlier scale-1 cold TPC-H generation took about 5.26
seconds. A normal rerun does not regenerate TPC-H.

## R2T Mechanism Performance

| Query | Sequential tau | Indexed tau | Indexed speedup | Parallel tau | Parallel speedup |
|---|---:|---:|---:|---:|---:|
| Q3-count | 0.148 ms | 0.016 ms | 9.18x | 0.457 ms | 0.32x |
| Q12-count | 0.322 ms | 0.016 ms | 20.54x | 0.519 ms | 0.62x |

The indexed method sorts contributions once and builds prefix sums. For all
tau values, it then uses binary search into the prefix sums instead of scanning
all private tuples repeatedly. Index construction itself takes only 0.043 ms
for Q3 and 0.092 ms for Q12.

Parallel tau is slower than sequential tau. There are only around 20 tau
candidates, and each NumPy truncation is already small, so thread scheduling
and result coordination cost more than the work they save.

## Warm Pipeline Comparison

The following comparison includes acquiring contributions and running one R2T
trial:

| Query | Database + sequential R2T | Cache + index build + indexed R2T | Total speedup |
|---|---:|---:|---:|
| Q3-count | 31.59 ms | 0.136 ms | 233.0x |
| Q12-count | 33.41 ms | 0.198 ms | 168.4x |

If many privacy trials are run after one contribution extraction, the cache
load and index-build costs are paid only once, making the indexed per-trial
cost the most relevant number.

## Engineering Decision

- Keep contribution disk caching for repeated runs of an unchanged query and
  dataset.
- Keep the prefix-indexed R2T implementation as the preferred acceleration.
- Retain parallel tau only as an experimental comparison; do not enable it by
  default for these workloads.
- Do not implement the paper's LP early-stop optimization yet. Early stop is
  designed to terminate expensive competing LP solvers. The current
  self-join-free indexed mechanism finishes in roughly 0.016 ms and has no LP
  iterations to stop.

## Limitations

The operating-system filesystem cache is not forcibly cleared, so cache-load
numbers represent realistic warm reruns rather than hardware-level cold reads.
These conclusions apply to the current self-join-free COUNT workloads. More
complex LP-based SPJA queries may benefit from true parallel solving and early
termination, as described in the paper.
