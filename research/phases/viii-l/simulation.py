"""Post-hoc synthetic demonstration of dependence from two-fold maxima."""
import json
from pathlib import Path

import numpy as np


def simulate(seed=910241, trials=50000):
    rng = np.random.default_rng(seed)
    values = rng.standard_normal((trials, 20))
    first, second = values[:, :10], values[:, 10:]
    alarms = (first > np.max(second, axis=1)[:, None]).sum(axis=1)
    alarms += (second > np.max(first, axis=1)[:, None]).sum(axis=1)
    independent = rng.binomial(20, 1/11, size=trials)
    return dict(seed=seed, trials=trials, score_model="IID standard normal scalar scores",
                groups=2, group_size=10, cutoff="opposite-group maximum, strict >",
                false_alarm_histogram={str(i):int((alarms == i).sum()) for i in range(11)},
                alarm_rate=float(alarms.sum()/(20*trials)),
                mean_alarms_per_trial=float(alarms.mean()),
                fraction_trials_with_zero_alarms=float((alarms == 0).mean()),
                fraction_trials_with_three_or_more=float((alarms >= 3).mean()),
                iid_bernoulli_control_p=1/11,
                control_fraction_zero=float((independent == 0).mean()),
                note="Synthetic score experiment only; not a real-data accuracy estimate")


if __name__ == "__main__":
    (Path(__file__).parent / "simulation_results.json").write_text(
        json.dumps(simulate(), sort_keys=True, separators=(",", ":")) + "\n")
