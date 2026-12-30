# Teton Dam (1976)

The 5 June 1976 failure of Teton Dam in Idaho is the canonical large-
scale embankment-dam failure case in the breach-hydrology literature.
The reservoir released approximately 3.08 × 10⁸ m³ in roughly
1.25 hours; eleven people died downstream.

This tutorial compares a single estimate and an ensemble with the reported
peak.

## Embankment parameters

| Parameter | Value |
|---|---:|
| Reservoir volume V_w | 3.08 × 10⁸ m³ |
| Breach height h_b | 86.9 m |
| Failure mode | Piping |
| Observed peak Q range | 50,000-80,000 m³/s |
| Observed B_avg | 151 m |
| Observed t_f | 1.25 hr |

Parameters are from the Wahl (2004) compilation.

## Deterministic point estimate

```python
import numpy as np
from swmm_breach import FailureMode, StorageCurve, froehlich, simulate

storage = StorageCurve(
    stage_m=np.array([0.0, 20.0, 40.0, 60.0, 80.0, 87.0]),
    volume_m3=np.array([0.0, 12e6, 60e6, 160e6, 290e6, 308e6]),
)

geom = froehlich.predict(
    volume_m3=308e6, height_m=86.9, crest_elevation_m=87.0,
    mode=FailureMode.PIPING,
)
hg = simulate(geom, storage, 87.0, 87.0, dt_s=10.0, duration_s=4*3600)

print(f"Deterministic peak: {hg.peak_outflow_m3s:,.0f} m^3/s")
# Output: about 106,000 m^3/s
```

The Froehlich (2008) breach geometry is reasonable (B_avg 168 m vs
observed 151 m; t_f 67.9 min vs observed 75 min, both within the 25%
accuracy typical of empirical regressions). The peak is still about a
third above the top of the reported range. The linear breach growth and
the weir equation are likely contributors, but that has not been tested.

## Probabilistic ensemble

```python
from swmm_breach.uncertainty import ensemble_simulate_multi_model

ens = ensemble_simulate_multi_model(
    storage=storage,
    crest_elevation_m=87.0,
    initial_stage_m=87.0,
    volume_m3=308e6,
    height_m=86.9,
    mode=FailureMode.PIPING,
    n_samples=2000,
    dt_s=15.0,
    duration_s=4 * 3600,
    rng=np.random.default_rng(20260511),
)

print(f"Peak Q 5/50/95: "
      f"{ens.peak_percentile(5):,.0f} / "
      f"{ens.peak_percentile(50):,.0f} / "
      f"{ens.peak_percentile(95):,.0f} m^3/s")
```

Output:

```
Peak Q 5/50/95: 40,344 / 93,579 / 178,820 m^3/s
```

## Result

![Teton Dam ensemble](../figures/teton_ensemble.png)

| Quantity | Value | vs observed |
|---|---:|---:|
| Observed peak (Wahl 2004) | 50,000-80,000 m³/s | — |
| Deterministic point estimate | 106,000 m³/s | above the range |
| Ensemble 5th percentile | 40,000 m³/s | below the range |
| Ensemble median | 94,000 m³/s | above the range |
| Ensemble 95th percentile | 179,000 m³/s | above the range |

The reported range lies inside the envelope, but the envelope spans more than a
factor of four and its median is high.

## Source

- Runnable script: [`demo_teton.py`](https://github.com/mf4633/swmm-breach/blob/main/demo_teton.py) (deterministic)
- Regression test: [`tests/test_uncertainty.py::test_multi_model_ensemble_brackets_observed_teton_peak`](https://github.com/mf4633/swmm-breach/blob/main/tests/test_uncertainty.py)
- Paper figure script: [`paper/generate_figures.py`](https://github.com/mf4633/swmm-breach/blob/main/paper/generate_figures.py)
