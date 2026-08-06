"""Benchmark cold/warm inputs and R2T acceleration variants."""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter
from typing import Callable

import numpy as np
import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from r2t_repro.r2t import (
    ContributionIndex,
    R2TResult,
    r2t_count,
    r2t_count_indexed,
    r2t_count_parallel,
)
from r2t_repro.tpch import (
    load_contribution_cache,
    load_query_contributions,
    save_contribution_cache,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/performance.yaml")
    return parser.parse_args()


def resolve(path: str) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else REPO_ROOT / candidate


def timed(iterations: int, operation: Callable[[int], object]) -> float:
    started = perf_counter()
    for iteration in range(iterations):
        operation(iteration)
    return (perf_counter() - started) / iterations


def main() -> None:
    config = yaml.safe_load(resolve(parse_args().config).read_text())
    dataset = config["dataset"]
    privacy = config["privacy"]
    benchmark = config["benchmark"]
    scale_factor = float(dataset["scale_factor"])
    database = resolve(dataset["database"])
    cache_directory = resolve(dataset["cache_directory"])
    rows: list[dict[str, object]] = []

    for query_name in config["queries"]:
        print(f"Benchmarking {query_name}...")
        loaded = load_query_contributions(database, scale_factor, query_name)
        contributions = loaded.contributions
        cache_path = cache_directory / f"{query_name}_sf_1_0.npy"

        started = perf_counter()
        save_contribution_cache(cache_path, contributions)
        cache_write_seconds = perf_counter() - started
        cache_load_seconds = timed(
            int(benchmark["cache_load_iterations"]),
            lambda _: load_contribution_cache(cache_path),
        )
        index_build_seconds = timed(
            int(benchmark["index_build_iterations"]),
            lambda _: ContributionIndex.build(contributions),
        )
        index = ContributionIndex.build(contributions)

        epsilon = float(privacy["epsilon"])
        beta = float(privacy["beta"])
        global_sensitivity = int(privacy["global_sensitivity"])
        base_seed = int(benchmark["seed"])

        with ThreadPoolExecutor(
            max_workers=int(benchmark["parallel_workers"])
        ) as executor:
            def sequential(iteration: int) -> R2TResult:
                return r2t_count(
                    contributions,
                    epsilon,
                    beta,
                    global_sensitivity,
                    np.random.default_rng(base_seed + iteration),
                )

            def indexed(iteration: int) -> R2TResult:
                return r2t_count_indexed(
                    index,
                    epsilon,
                    beta,
                    global_sensitivity,
                    np.random.default_rng(base_seed + iteration),
                )

            def parallel(iteration: int) -> R2TResult:
                return r2t_count_parallel(
                    contributions,
                    epsilon,
                    beta,
                    global_sensitivity,
                    np.random.default_rng(base_seed + iteration),
                    executor,
                )

            for seed_offset in range(int(benchmark["equivalence_seeds"])):
                expected = sequential(seed_offset)
                if indexed(seed_offset) != expected or parallel(seed_offset) != expected:
                    raise RuntimeError(
                        f"Acceleration result mismatch for {query_name}, "
                        f"seed offset {seed_offset}"
                    )

            mechanism_iterations = int(benchmark["mechanism_iterations"])
            sequential_seconds = timed(mechanism_iterations, sequential)
            indexed_seconds = timed(mechanism_iterations, indexed)
            parallel_seconds = timed(mechanism_iterations, parallel)

        measurements = [
            ("input", "database_contribution_query", loaded.query_seconds, 1),
            ("input", "contribution_cache_write", cache_write_seconds, 1),
            (
                "input",
                "contribution_cache_load",
                cache_load_seconds,
                int(benchmark["cache_load_iterations"]),
            ),
            (
                "setup",
                "contribution_index_build",
                index_build_seconds,
                int(benchmark["index_build_iterations"]),
            ),
            ("mechanism", "sequential_tau", sequential_seconds, mechanism_iterations),
            ("mechanism", "indexed_tau", indexed_seconds, mechanism_iterations),
            ("mechanism", "parallel_tau", parallel_seconds, mechanism_iterations),
        ]
        for category, method, seconds, iterations in measurements:
            baseline = (
                loaded.query_seconds
                if category == "input"
                else sequential_seconds
                if category == "mechanism"
                else None
            )
            rows.append(
                {
                    "query": query_name,
                    "scale_factor": scale_factor,
                    "private_tuples": len(contributions),
                    "category": category,
                    "method": method,
                    "iterations": iterations,
                    "seconds_per_operation": seconds,
                    "speedup_vs_category_baseline": (
                        baseline / seconds if baseline is not None else None
                    ),
                    "equivalent_to_sequential": True,
                }
            )

    frame = pd.DataFrame(rows)
    output = resolve(config["output"])
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    print(frame.to_string(index=False))


if __name__ == "__main__":
    main()
