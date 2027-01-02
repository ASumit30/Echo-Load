"""Post-hoc scalar illustration of the four-normal calibration rule."""
import json
from pathlib import Path
import numpy as np


def simulate(seed=910242,trials=50000):
    rng=np.random.default_rng(seed)
    iid=rng.normal(size=(trials,5))
    innovations=rng.normal(size=(trials,5))
    ar=np.empty_like(innovations)
    ar[:,0]=innovations[:,0]
    for i in range(1,5):
        ar[:,i]=.9*ar[:,i-1]+np.sqrt(1-.9**2)*innovations[:,i]
    shift=rng.normal(size=(trials,5))
    shift[:,-1]+=.75
    def case(x):
        alarms=x[:,-1]>np.max(x[:,:4],axis=1)
        return dict(alarms=int(alarms.sum()),rate=float(alarms.mean()))
    return dict(seed=seed,trials=trials,calibration_count=4,
        rule="calibration maximum, strict greater-than",ar1_rho=.9,normal_shift=.75,
        cases={"iid_normal":case(iid),"ar1_normal":case(ar),"shifted_normal":case(shift)},
        note="Synthetic scalar scores; not MFAD recordings or a machine accuracy estimate")


if __name__=="__main__":
    (Path(__file__).parent/"simulation_results.json").write_text(
        json.dumps(simulate(),sort_keys=True,separators=(",", ":"))+"\n")
