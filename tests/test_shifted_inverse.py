from math import ceil, log

import numpy as np

from r2t_repro.shifted_inverse import ShiftedInverseCount, count_intervals


def test_interval_scores_match_pointwise_definition():
    epsilon, beta, domain = 4.0, 0.25, 20
    tau = ceil(2 / epsilon * log((domain + 1) / beta))
    contributions = np.array([1, 4, 2, 3, 2, 1, 3, 1])
    values = [sum(sorted(contributions)[:max(0, len(contributions) - j)]) for j in range(2 * tau + 1)]
    intervals = count_intervals(contributions, epsilon, beta, domain)
    mechanism = ShiftedInverseCount(contributions, epsilon, beta, domain)
    point_weights = []
    for r in range(domain + 1):
        expected = -tau - 1
        for j in range(1, 2 * tau + 1):
            if j <= tau and values[j] < r <= values[j - 1]:
                expected = -tau + j - 1
            if j > tau and values[j] <= r < values[j - 1]:
                expected = tau - j
        if r == values[tau]:
            expected = 0
        assert [s for lo, hi, s in intervals if lo <= r <= hi] == [expected]
        point_weights.append(np.exp(epsilon / 2 * expected))
    assert np.allclose(mechanism.probabilities, [sum(point_weights[lo:hi+1]) / sum(point_weights) for lo, hi, _ in intervals])


def test_empty_count_covers_public_domain_once():
    intervals = count_intervals(np.array([], dtype=int), 0.8, 0.1, 10)
    assert sorted((lo, hi) for lo, hi, _ in intervals) == [(0, 0), (1, 10)]
