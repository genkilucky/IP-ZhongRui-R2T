"""Shifted Inverse Algorithm 2 for one owner per counted tuple."""

from math import ceil, log

import numpy as np


def count_intervals(contributions, epsilon, beta, upper_bound):
    """Return inclusive integer intervals (low, high, score) on [0, D]."""
    tau = ceil(2 / epsilon * log((upper_bound + 1) / beta))
    total = int(contributions.sum())
    if not 0 <= total <= upper_bound:
        raise ValueError("count outside the public output domain")
    k = min(len(contributions), 2 * tau)
    top = np.sort(np.partition(contributions, len(contributions) - k)[-k:])[::-1] if k else []
    bounds = [total]
    for j in range(2 * tau):
        bounds.append(bounds[-1] - (int(top[j]) if j < k else 0))

    intervals = [(0, bounds[-1] - 1, -tau - 1), (total + 1, upper_bound, -tau - 1)]
    intervals.append((bounds[tau], bounds[tau], 0))
    for j in range(1, 2 * tau + 1):
        if j <= tau:
            intervals.append((bounds[j] + 1, bounds[j - 1], -tau + j - 1))
        else:
            intervals.append((bounds[j], bounds[j - 1] - 1, tau - j))
    return [(lo, hi, score) for lo, hi, score in intervals if lo <= hi]


class ShiftedInverseCount:
    def __init__(self, contributions, epsilon, beta, upper_bound):
        intervals = np.asarray(count_intervals(contributions, epsilon, beta, upper_bound), dtype=np.int64)
        self.low, self.high, scores = intervals.T
        log_weights = np.log(self.high - self.low + 1) + epsilon / 2 * scores
        weights = np.exp(log_weights - log_weights.max())
        self.probabilities = weights / weights.sum()

    def sample(self, rng):
        i = rng.choice(len(self.low), p=self.probabilities)
        return int(rng.integers(self.low[i], self.high[i] + 1))
