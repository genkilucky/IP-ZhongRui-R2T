"""Experiment entrypoint placeholder for the R2T reproduction."""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--debug", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config_path = Path(args.config)
    config = yaml.safe_load(config_path.read_text())

    trials = config["trials"]["debug" if args.debug else "final"]
    print(f"Loaded config: {config_path}")
    print(f"Dataset: {config['dataset']['name']}")
    print(f"Queries: {[q['name'] for q in config['queries']]}")
    print(f"Epsilons: {config['privacy']['epsilons']}")
    print(f"Trials: {trials}")
    print("Implementation TODO: data load, contribution extraction, R2T tau search, baselines.")


if __name__ == "__main__":
    main()

