"""Run a supported count query over multiple TPC-H scale factors."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from r2t_repro.experiment import ExperimentFrames, run_query_experiment


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/scalability.yaml")
    parser.add_argument("--trials", type=int)
    return parser.parse_args()


def resolve(path: str) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else REPO_ROOT / candidate


def database_path(directory: Path, scale_factor: float) -> Path:
    token = str(scale_factor).replace(".", "_")
    return directory / f"tpch_sf_{token}.duckdb"


def main() -> None:
    args = parse_args()
    config = yaml.safe_load(resolve(args.config).read_text())
    dataset = config["dataset"]
    privacy = config["privacy"]
    database_directory = resolve(dataset["database_directory"])

    runs: list[ExperimentFrames] = []
    for scale_factor_value in dataset["scale_factors"]:
        scale_factor = float(scale_factor_value)
        print(f"Running TPC-H SF={scale_factor}...")
        runs.append(
            run_query_experiment(
                database=database_path(database_directory, scale_factor),
                scale_factor=scale_factor,
                query_name=config["query"]["name"],
                epsilons=[float(value) for value in privacy["epsilons"]],
                beta=float(privacy["beta"]),
                global_sensitivity=int(privacy["global_sensitivity"]),
                trials=args.trials or int(config["trials"]),
                seed=int(config["seed"]),
            )
        )

    combined = {
        "trials": pd.concat([run.trials for run in runs], ignore_index=True),
        "accuracy": pd.concat([run.accuracy for run in runs], ignore_index=True),
        "performance": pd.concat(
            [run.performance for run in runs], ignore_index=True
        ),
        "dataset": pd.concat([run.dataset for run in runs], ignore_index=True),
    }

    for name, frame in combined.items():
        path = resolve(config["output"][name])
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(path, index=False)

    r2t_accuracy = combined["accuracy"].query("method == 'r2t'")
    print(combined["dataset"].to_string(index=False))
    print(
        r2t_accuracy[
            ["scale_factor", "epsilon", "true_answer", "trimmed_mean_relative_error"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
