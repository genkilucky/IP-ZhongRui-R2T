from __future__ import annotations

from concurrent.futures import Executor
from dataclasses import dataclass
from math import log

import numpy as np

from .noise import tau_grid


@dataclass(frozen=True)
class R2TResult:
    answer: float
    selected_tau: int
    truncated_answer: int


@dataclass(frozen=True)
class ContributionIndex:
    sorted_contributions: np.ndarray
    prefix_sums: np.ndarray

    @classmethod
    def build(cls, contributions: np.ndarray) -> "ContributionIndex":
        sorted_contributions = np.sort(contributions.astype(np.int64, copy=False))
        prefix_sums = np.concatenate(
            (np.asarray([0], dtype=np.int64), np.cumsum(sorted_contributions))
        )
        return cls(sorted_contributions, prefix_sums)

    def truncated_counts(self, taus: np.ndarray) -> np.ndarray:
        positions = np.searchsorted(
            self.sorted_contributions, taus, side="right"
        )
        return self.prefix_sums[positions]


def naive_truncated_count(contributions: np.ndarray, tau: int) -> int:
    """Paper's self-join-free truncation: remove private tuples above tau."""
    return int(contributions[contributions <= tau].sum())


def r2t_count(
    contributions: np.ndarray,
    epsilon: float,
    beta: float,
    global_sensitivity: int,
    rng: np.random.Generator,
) -> R2TResult:
    """Run R2T equations (7)-(8) for a self-join-free COUNT query.

    The number of tau candidates is used in place of log(GS_Q), which is
    equivalent for a power-of-two GS_Q and keeps composition exact when the
    configured bound is not a power of two.
    """
    taus = tau_grid(global_sensitivity)
    candidate_count = len(taus)
    correction_log = log(candidate_count / beta)

    best_answer = 0.0
    best_tau = 0
    best_truncated = 0
    for tau in taus:
        truncated = naive_truncated_count(contributions, tau)
        scale = candidate_count * tau / epsilon
        correction = candidate_count * correction_log * tau / epsilon
        candidate = truncated + float(rng.laplace(0.0, scale)) - correction
        if candidate > best_answer:
            best_answer = candidate
            best_tau = tau
            best_truncated = truncated

    return R2TResult(
        answer=best_answer,
        selected_tau=best_tau,
        truncated_answer=best_truncated,
    )


def r2t_count_indexed(
    index: ContributionIndex,
    epsilon: float,
    beta: float,
    global_sensitivity: int,
    rng: np.random.Generator,
) -> R2TResult:
    taus = np.asarray(tau_grid(global_sensitivity), dtype=np.int64)
    truncated = index.truncated_counts(taus)
    return _r2t_from_truncated_counts(
        taus, truncated, epsilon, beta, rng
    )


def r2t_count_parallel(
    contributions: np.ndarray,
    epsilon: float,
    beta: float,
    global_sensitivity: int,
    rng: np.random.Generator,
    executor: Executor,
) -> R2TResult:
    taus = np.asarray(tau_grid(global_sensitivity), dtype=np.int64)
    truncated = np.fromiter(
        executor.map(
            lambda tau: naive_truncated_count(contributions, int(tau)), taus
        ),
        dtype=np.int64,
        count=len(taus),
    )
    return _r2t_from_truncated_counts(
        taus, truncated, epsilon, beta, rng
    )


def _r2t_from_truncated_counts(
    taus: np.ndarray,
    truncated: np.ndarray,
    epsilon: float,
    beta: float,
    rng: np.random.Generator,
) -> R2TResult:
    candidate_count = len(taus)
    correction_log = log(candidate_count / beta)
    scales = candidate_count * taus / epsilon
    corrections = candidate_count * correction_log * taus / epsilon
    noises = np.asarray(
        [float(rng.laplace(0.0, scale)) for scale in scales]
    )
    candidates = truncated + noises - corrections
    winner = int(np.argmax(candidates))

    if candidates[winner] <= 0.0:
        return R2TResult(answer=0.0, selected_tau=0, truncated_answer=0)
    return R2TResult(
        answer=float(candidates[winner]),
        selected_tau=int(taus[winner]),
        truncated_answer=int(truncated[winner]),
    )


def global_sensitivity_laplace(
    true_answer: int,
    epsilon: float,
    global_sensitivity: int,
    rng: np.random.Generator,
) -> float:
    return true_answer + float(rng.laplace(0.0, global_sensitivity / epsilon))
