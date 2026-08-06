from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .metrics import relative_error, summarize_errors
from .r2t import global_sensitivity_laplace, r2t_count
from .tpch import load_query_contributions


@dataclass(frozen=True)
class ExperimentFrames:
    trials: pd.DataFrame
    accuracy: pd.DataFrame
    performance: pd.DataFrame
    dataset: pd.DataFrame


def run_query_experiment(
    *,
    database: Path,
    scale_factor: float,
    query_name: str,
    epsilons: list[float],
    beta: float,
    global_sensitivity: int,
    trials: int,
    seed: int,
) -> ExperimentFrames:
    load = load_query_contributions(database, scale_factor, query_name)
    contributions = load.contributions
    true_answer = load.true_answer
    max_contribution = int(contributions.max(initial=0))

    trial_rows: list[dict[str, object]] = []
    performance_rows: list[dict[str, object]] = [
        {
            "query": query_name,
            "scale_factor": scale_factor,
            "stage": "data_generation",
            "seconds": load.generation_seconds,
            "cold_start": load.generated,
        },
        {
            "query": query_name,
            "scale_factor": scale_factor,
            "stage": "contribution_query",
            "seconds": load.query_seconds,
            "cold_start": load.generated,
        },
    ]

    for epsilon_index, epsilon in enumerate(epsilons):
        mechanism_seconds = {"r2t": 0.0, "naive_laplace_gs": 0.0}
        for trial in range(trials):
            base_seed = seed + epsilon_index * 100_000 + trial * 10

            started = perf_counter()
            r2t = r2t_count(
                contributions,
                epsilon,
                beta,
                global_sensitivity,
                np.random.default_rng(base_seed),
            )
            mechanism_seconds["r2t"] += perf_counter() - started

            started = perf_counter()
            baseline_answer = global_sensitivity_laplace(
                true_answer,
                epsilon,
                global_sensitivity,
                np.random.default_rng(base_seed + 1),
            )
            mechanism_seconds["naive_laplace_gs"] += perf_counter() - started

            for method, answer, selected_tau, truncated_answer in (
                ("r2t", r2t.answer, r2t.selected_tau, r2t.truncated_answer),
                ("naive_laplace_gs", baseline_answer, None, None),
            ):
                trial_rows.append(
                    {
                        "method": method,
                        "query": query_name,
                        "scale_factor": scale_factor,
                        "epsilon": epsilon,
                        "trial": trial,
                        "true_answer": true_answer,
                        "noisy_answer": answer,
                        "absolute_error": abs(answer - true_answer),
                        "relative_error": relative_error(answer, true_answer),
                        "selected_tau": selected_tau,
                        "truncated_answer": truncated_answer,
                    }
                )

        for method, elapsed in mechanism_seconds.items():
            performance_rows.append(
                {
                    "query": query_name,
                    "scale_factor": scale_factor,
                    "stage": f"{method}_per_trial_epsilon_{epsilon}",
                    "seconds": elapsed / trials,
                    "cold_start": False,
                }
            )

    trials_frame = pd.DataFrame(trial_rows)
    accuracy_rows: list[dict[str, object]] = []
    for (method, epsilon), group in trials_frame.groupby(["method", "epsilon"]):
        accuracy_rows.append(
            {
                "method": method,
                "query": query_name,
                "primary_private_relation": load.primary_private_relation,
                "scale_factor": scale_factor,
                "epsilon": epsilon,
                "trials": trials,
                "true_answer": true_answer,
                **summarize_errors(group["relative_error"].tolist()),
            }
        )

    dataset_frame = pd.DataFrame(
        [
            {
                "query": query_name,
                "scale_factor": scale_factor,
                "customer_rows": load.customer_rows,
                "orders_rows": load.orders_rows,
                "lineitem_rows": load.lineitem_rows,
                "contributing_private_tuples": len(contributions),
                "true_answer": true_answer,
                "contribution_sum": int(contributions.sum()),
                "max_contribution": max_contribution,
                "database_generated": load.generated,
            }
        ]
    )

    return ExperimentFrames(
        trials=trials_frame,
        accuracy=pd.DataFrame(accuracy_rows).sort_values(["epsilon", "method"]),
        performance=pd.DataFrame(performance_rows),
        dataset=dataset_frame,
    )
