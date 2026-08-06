from __future__ import annotations

import numpy as np


def laplace(scale: float, rng: np.random.Generator | None = None) -> float:
    generator = rng or np.random.default_rng()
    return float(generator.laplace(0.0, scale))


def tau_grid(global_sensitivity: int, start: int = 2, growth: int = 2) -> list[int]:
    if global_sensitivity < start:
        return [global_sensitivity]
    if growth <= 1:
        raise ValueError("growth must be greater than 1")

    values: list[int] = []
    tau = start
    while tau <= global_sensitivity:
        values.append(tau)
        tau *= growth
    if values and values[-1] != global_sensitivity:
        values.append(global_sensitivity)
    return values
