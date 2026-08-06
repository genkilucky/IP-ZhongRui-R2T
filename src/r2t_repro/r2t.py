from __future__ import annotations

from dataclasses import dataclass
from math import log

import numpy as np

from .noise import tau_grid


@dataclass(frozen=True)
class R2TResult:
    answer: float
    selected_tau: int
    truncated_answer: int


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


def global_sensitivity_laplace(
    true_answer: int,
    epsilon: float,
    global_sensitivity: int,
    rng: np.random.Generator,
) -> float:
    return true_answer + float(rng.laplace(0.0, global_sensitivity / epsilon))

