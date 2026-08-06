"""Run the reproducible single-scale TPC-H Q3 smoke experiment."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from r2t_repro.experiment import run_query_experiment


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
    config = yaml.safe_load(resolve(args.config).read_text())
    dataset = config["dataset"]
    privacy = config["privacy"]

    frames = run_query_experiment(
        database=resolve(dataset["database"]),
        scale_factor=float(dataset["scale_factor"]),
        query_name=config["query"]["name"],
        epsilons=[float(value) for value in privacy["epsilons"]],
        beta=float(privacy["beta"]),
        global_sensitivity=int(privacy["global_sensitivity"]),
        trials=args.trials or int(config["trials"]),
        seed=int(config["seed"]),
    )

    for frame, destination in (
        (frames.trials, config["output"]["trials"]),
        (frames.accuracy, config["output"]["accuracy"]),
        (frames.performance, config["output"]["performance"]),
    ):
        path = resolve(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(path, index=False)

    print(frames.dataset.to_string(index=False))
    print(frames.accuracy.to_string(index=False))


if __name__ == "__main__":
    main()
