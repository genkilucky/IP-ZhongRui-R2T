from __future__ import annotations

import numpy as np


def relative_error(noisy: float, true: float) -> float:
    return abs(noisy - true) / max(abs(true), 1.0)


def trimmed_mean(values: list[float], drop_best: int = 20, drop_worst: int = 20) -> float:
    if len(values) <= drop_best + drop_worst:
        return float(np.mean(values))
    ordered = sorted(values)
    return float(np.mean(ordered[drop_best : len(ordered) - drop_worst]))


def summarize_errors(values: list[float]) -> dict[str, float]:
    return {
        "mean_relative_error": float(np.mean(values)),
        "trimmed_mean_relative_error": trimmed_mean(values),
        "median_relative_error": float(np.median(values)),
        "std_relative_error": float(np.std(values)),
    }
