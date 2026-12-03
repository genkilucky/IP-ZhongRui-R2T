"""Compare R2T and Shifted Inverse on the same order-private Q12 input."""

from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from r2t_repro.metrics import summarize_errors
from r2t_repro.noise import tau_grid
from r2t_repro.r2t import ContributionIndex, _r2t_from_truncated_counts
from r2t_repro.shifted_inverse import ShiftedInverseCount
from r2t_repro.tpch import load_query_contributions


def main():
    cfg = yaml.safe_load((ROOT / 'configs/q12_paper_orders.yaml').read_text())
    sf = cfg['dataset']['scale_factor']
    privacy = cfg['privacy']
    bound = privacy['global_sensitivity']
    beta = privacy['beta']
    # Public experiment universe: at most the SF=1 order capacity, each
    # contributing at most the same public cap used by the R2T baseline.
    assert sf == 1.0
    domain = 1_500_000 * bound
    loaded = load_query_contributions(ROOT / cfg['dataset']['database'], sf, cfg['query']['name'])
    values = loaded.contributions
    truth = loaded.true_answer
    rows, summary = [], []
    for epsilon in privacy['epsilons']:
        start = perf_counter()
        taus = np.array(tau_grid(bound))
        truncated = ContributionIndex.build(values).truncated_counts(taus)
        r2t_setup = perf_counter() - start
        start = perf_counter()
        si = ShiftedInverseCount(values, epsilon, beta, domain)
        si_setup = perf_counter() - start
        methods = [
            ('r2t', r2t_setup, lambda rng: _r2t_from_truncated_counts(taus, truncated, epsilon, beta, rng).answer),
            ('shifted_inverse', si_setup, si.sample),
        ]
        for name, setup, run in methods:
            errors, elapsed = [], []
            for trial in range(cfg['trials']):
                rng = np.random.default_rng(cfg['seed'] + trial * 10)
                start = perf_counter()
                answer = run(rng)
                elapsed.append(perf_counter() - start)
                errors.append(abs(answer - truth) / truth)
                rows.append(dict(method=name, epsilon=epsilon, trial=trial, true_answer=truth,
                                 answer=answer, relative_error=errors[-1], sample_seconds=elapsed[-1]))
            summary.append(dict(method=name, epsilon=epsilon, trials=len(errors), true_answer=truth,
                                public_output_bound=domain if name == 'shifted_inverse' else None,
                                query_seconds=loaded.query_seconds, setup_seconds=setup,
                                mean_sample_seconds=np.mean(elapsed), **summarize_errors(errors)))
    pd.DataFrame(rows).to_csv(ROOT / 'results/q12_algorithm_trials.csv', index=False)
    frame = pd.DataFrame(summary)
    frame.to_csv(ROOT / 'results/q12_algorithm_comparison.csv', index=False)
    print(frame.to_string(index=False))


if __name__ == '__main__':
    main()
