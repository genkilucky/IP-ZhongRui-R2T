from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from r2t_repro.noise import tau_grid
from r2t_repro.r2t import (
    ContributionIndex,
    naive_truncated_count,
    r2t_count,
    r2t_count_indexed,
    r2t_count_parallel,
)


def test_tau_grid_includes_configured_bound() -> None:
    assert tau_grid(10) == [2, 4, 8, 10]


def test_naive_truncation_removes_high_contribution_private_tuples() -> None:
    contributions = np.asarray([1, 2, 3, 8])
    assert naive_truncated_count(contributions, tau=3) == 6
    assert naive_truncated_count(contributions, tau=8) == 14


def test_r2t_is_reproducible_for_a_fixed_seed() -> None:
    contributions = np.asarray([1, 2, 3, 8])
    first = r2t_count(contributions, 0.8, 0.1, 16, np.random.default_rng(7))
    second = r2t_count(contributions, 0.8, 0.1, 16, np.random.default_rng(7))
    assert first == second


def test_r2t_returns_zero_when_all_adjusted_candidates_are_negative() -> None:
    result = r2t_count(
        np.asarray([1]), 0.01, 0.1, 16, np.random.default_rng(7)
    )
    assert result.answer == 0.0
    assert result.selected_tau == 0


def test_indexed_and_parallel_r2t_match_sequential() -> None:
    contributions = np.asarray([1, 2, 3, 8, 13])
    expected = r2t_count(contributions, 0.8, 0.1, 16, np.random.default_rng(9))
    indexed = r2t_count_indexed(
        ContributionIndex.build(contributions),
        0.8,
        0.1,
        16,
        np.random.default_rng(9),
    )
    with ThreadPoolExecutor(max_workers=2) as executor:
        parallel = r2t_count_parallel(
            contributions,
            0.8,
            0.1,
            16,
            np.random.default_rng(9),
            executor,
        )

    assert indexed == expected
    assert parallel == expected
