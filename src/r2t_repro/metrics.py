from __future__ import annotations

import numpy as np


def relative_error(noisy: float, true: float) -> float:
    return abs(noisy - true) / max(abs(true), 1.0)


def trimmed_mean(values: list[float], drop_best: int = 20, drop_worst: int = 20) -> float:
    if len(values) <= drop_best + drop_worst:
        return float(np.mean(values))
    ordered = sorted(values)
    return float(np.mean(ordered[drop_best : len(ordered) - drop_worst]))

