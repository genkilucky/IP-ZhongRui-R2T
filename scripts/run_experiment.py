"""Run the reproducible TPC-H Q3 smoke experiment."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from r2t_repro.metrics import relative_error, summarize_errors
from r2t_repro.r2t import global_sensitivity_laplace, r2t_count
from r2t_repro.tpch import load_q3_contributions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/smoke.yaml")
    parser.add_argument("--trials", type=int)
    return parser.parse_args()


def resolve(path: str) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else REPO_ROOT / candidate


def main() -> None:
    args = parse_args()
    config_path = resolve(args.config)
    config = yaml.safe_load(config_path.read_text())
    trials = args.trials or int(config["trials"])

    dataset = config["dataset"]
    privacy = config["privacy"]
    output = config["output"]
    seed = int(config["seed"])

    load = load_q3_contributions(
        resolve(dataset["database"]), float(dataset["scale_factor"])
    )
    contributions = load.contributions
    true_answer = load.true_answer
    max_contribution = int(contributions.max(initial=0))

    trial_rows: list[dict[str, object]] = []
    performance_rows: list[dict[str, object]] = [
        {
            "query": config["query"]["name"],
            "scale_factor": dataset["scale_factor"],
            "stage": "data_generation",
            "seconds": load.generation_seconds,
            "cold_start": load.generated,
        },
        {
            "query": config["query"]["name"],
            "scale_factor": dataset["scale_factor"],
            "stage": "contribution_query",
            "seconds": load.query_seconds,
            "cold_start": load.generated,
        },
    ]

    for epsilon_index, epsilon in enumerate(privacy["epsilons"]):
        mechanism_seconds = {"r2t": 0.0, "naive_laplace_gs": 0.0}
        for trial in range(trials):
            base_seed = seed + epsilon_index * 100_000 + trial * 10

            started = perf_counter()
            r2t = r2t_count(
                contributions,
                float(epsilon),
                float(privacy["beta"]),
                int(privacy["global_sensitivity"]),
                np.random.default_rng(base_seed),
            )
            mechanism_seconds["r2t"] += perf_counter() - started

            started = perf_counter()
            baseline_answer = global_sensitivity_laplace(
                true_answer,
                float(epsilon),
                int(privacy["global_sensitivity"]),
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
                        "query": config["query"]["name"],
                        "scale_factor": dataset["scale_factor"],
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
                    "query": config["query"]["name"],
                    "scale_factor": dataset["scale_factor"],
                    "stage": f"{method}_per_trial_epsilon_{epsilon}",
                    "seconds": elapsed / trials,
                    "cold_start": False,
                }
            )

    trials_frame = pd.DataFrame(trial_rows)
    accuracy_rows: list[dict[str, object]] = []
    for (method, epsilon), group in trials_frame.groupby(["method", "epsilon"]):
        summary = summarize_errors(group["relative_error"].tolist())
        accuracy_rows.append(
            {
                "method": method,
                "query": config["query"]["name"],
                "scale_factor": dataset["scale_factor"],
                "epsilon": epsilon,
                "trials": trials,
                "true_answer": true_answer,
                **summary,
            }
        )

    accuracy_frame = pd.DataFrame(accuracy_rows).sort_values(["epsilon", "method"])
    performance_frame = pd.DataFrame(performance_rows)

    for frame, destination in (
        (trials_frame, output["trials"]),
        (accuracy_frame, output["accuracy"]),
        (performance_frame, output["performance"]),
    ):
        path = resolve(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(path, index=False)

    print(f"TPC-H SF: {dataset['scale_factor']}")
    print(
        f"Rows: customer={load.customer_rows}, orders={load.orders_rows}, "
        f"lineitem={load.lineitem_rows}"
    )
    print(f"Contributing customers: {len(contributions)}")
    print(f"True Q3-count: {true_answer}")
    print(f"Maximum customer contribution: {max_contribution}")
    print(accuracy_frame.to_string(index=False))


if __name__ == "__main__":
    main()
