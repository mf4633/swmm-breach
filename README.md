# swmm-breach

[![tests](https://github.com/mf4633/swmm-breach/actions/workflows/test.yml/badge.svg)](https://github.com/mf4633/swmm-breach/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20172073.svg)](https://doi.org/10.5281/zenodo.20172073)
[![Preprint](https://img.shields.io/badge/preprint-EarthArXiv%2013032-orange.svg)](https://eartharxiv.org/repository/view/13032/)

Probabilistic dam-breach hydrograph forecasting for EPA SWMM and PCSWMM users.

> **Correction, version 0.9.0 (30 December 2026).** Versions 0.8.0 and earlier
> give wrong results. Do not rely on them, and recheck any work that used them.
>
> - Storage curves read from a SWMM `.inp` were taken as volume. SWMM defines
>   them as surface area.
> - Feet were read as metres in US-unit projects.
> - The regression's average breach width was used as the bottom width, which
>   made breaches too large.
> - The side-slope term of the breach weir was wrong.
>
> The validation figures in EarthArXiv preprint 13032 and in the Zenodo archives
> of those versions are affected. See the [changelog](CHANGELOG.md).

`swmm-breach` predicts embankment-dam breach geometry from published
empirical regressions (Froehlich 2008) and routes the breach through a
reservoir storage curve to produce an outflow hydrograph that can be fed
back into SWMM as an `INFLOWS` time series.

## Status

v0.9.0. Implemented:

- Froehlich (2008) and Froehlich (1995) breach parameter regressions
  (`B_avg`, `t_f`) for piping and overtopping failure modes
- Trapezoidal-breach broad-crested-weir outflow
- Level-pool reservoir routing with linear breach growth
- **Monte Carlo propagation of breach-parameter uncertainty** with
  ensemble hydrographs and percentile envelopes
- **Multi-model uncertainty**: ensemble can sample across both
  parameter and model uncertainty (Froehlich 2008 vs. 1995)
- SWMM 5.x `.inp` integration (pre-processing): parse `[STORAGE]`
  (TABULAR) + `[CURVES]` (area curves, integrated to volume; feet or metres), emit pasteable `[TIMESERIES]` + `[INFLOWS]`
  blocks with CFS/CMS conversion
- SWMM 5.x `.out` integration (post-processing): read header, node and
  link time series for the standard reporting variables, validated
  against EPA SWMM 5.2.4 engine output (see below)

Planned:

- Xu-Zhang (2009), MacDonald-Langridge (1984), and NWS BREACH parameter sets
- Functional storage shapes; pyswmm/swmm-toolkit interop
- Muskingum routing for downstream channel attenuation
- Inundation envelope (normal-depth or simplified 2D)

## Install

```bash
pip install swmm-breach          # from PyPI (when published)
pip install -e ".[test]"          # from source, with test deps
```

Requires Python >= 3.9 and NumPy.

## Quick start

```python
import numpy as np
from swmm_breach import FailureMode, StorageCurve, froehlich, simulate

storage = StorageCurve(
    stage_m=np.array([0, 20, 40, 60, 80, 87]),
    volume_m3=np.array([0, 12e6, 60e6, 160e6, 290e6, 308e6]),
)

geom = froehlich.predict(
    volume_m3=308e6,
    height_m=86.9,
    crest_elevation_m=87.0,
    mode=FailureMode.PIPING,
)

hg = simulate(
    geometry=geom,
    storage=storage,
    crest_elevation_m=87.0,
    initial_stage_m=87.0,
    dt_s=10.0,
    duration_s=8 * 3600,
)

print(f"Peak outflow:  {hg.peak_outflow_m3s:,.0f} m^3/s")
print(f"Time to peak:  {hg.time_to_peak_s/60:.1f} min")
```

## SWMM round-trip

```python
from datetime import datetime
from swmm_breach import FailureMode, froehlich, simulate
from swmm_breach.swmm import load_storage_curve, format_inflows_block

# 1. Pull a storage curve straight out of an existing .inp
sc, node = load_storage_curve("model.inp", "TetonRes")
crest = node.invert_elevation + node.max_depth

# 2. Predict breach geometry and route the breach
geom = froehlich.predict(
    volume_m3=sc.volume_at(crest),
    height_m=node.max_depth,
    crest_elevation_m=crest,
    mode=FailureMode.PIPING,
)
hg = simulate(geom, sc, crest, initial_stage_m=crest, dt_s=10.0,
              duration_s=4*3600)

# 3. Emit a SWMM-pasteable inflow block for the downstream node
print(format_inflows_block(
    hg, node_name="DownstreamOutfall",
    timeseries_name="TS_TetonBreach",
    start_datetime=datetime(2026, 6, 5, 14, 0),
    units="CMS",  # or "CFS" if FLOW_UNITS in [OPTIONS] is CFS
    decimate=6,    # write every minute when dt_s=10
))
```

Paste the printed snippet into the project's `.inp` and re-run SWMM.

## Probabilistic forecasting

Wahl (2004) showed that breach-parameter regressions carry large
prediction uncertainty (bands of about +/-0.3 to 1.0 log10 units).
`swmm_breach.uncertainty` samples that uncertainty and routes each draw:

```python
import numpy as np
from swmm_breach import FailureMode, StorageCurve
from swmm_breach.uncertainty import ensemble_simulate

storage = StorageCurve(
    stage_m=np.array([0, 20, 40, 60, 80, 87]),
    volume_m3=np.array([0, 12e6, 60e6, 160e6, 290e6, 308e6]),
)

ens = ensemble_simulate(
    storage=storage,
    crest_elevation_m=87.0,
    initial_stage_m=87.0,
    volume_m3=308e6,
    height_m=86.9,
    mode=FailureMode.PIPING,
    n_samples=2000,
    rng=np.random.default_rng(42),
)

low, med, high = ens.envelope(low_pct=5, high_pct=95)
print(f"5/50/95 peak Q: "
      f"{ens.peak_percentile(5):,.0f} / "
      f"{ens.peak_percentile(50):,.0f} / "
      f"{ens.peak_percentile(95):,.0f} m^3/s")
```

For the Teton Dam scenario above, the multi-model 5-95 envelope is
40,000-179,000 m^3/s and the single estimate is 106,000 m^3/s. The
historically reported peak is about 50,000-80,000 m^3/s.

To plot the ensemble envelope, install with the `viz` extra:

```bash
pip install -e ".[viz]"
```

```python
import matplotlib.pyplot as plt
ax = ens.plot_envelope(show_realizations=True, n_realizations=20)
plt.show()
```

## Reading SWMM `.out` results

After re-running SWMM with the breach inflow, pull the downstream
response back out for inundation reporting:

```python
from swmm_breach.output import NodeVariable, LinkVariable, node_series, link_series

t, depth = node_series("model.out", "DownstreamJN", NodeVariable.DEPTH)
_, head  = node_series("model.out", "DownstreamJN", NodeVariable.HEAD)
_, flow  = link_series("model.out", "Outfall_Pipe", LinkVariable.FLOW)

print(f"Max downstream depth: {depth.max():.2f} m at t = {t[depth.argmax()]/60:.1f} min")
```

## Validation

The Froehlich (2008) regressions reproduce the observed Teton Dam (1976)
breach geometry to within the typical 25 % accuracy of empirical breach
formulas:

| Parameter            | Observed | Predicted |
|----------------------|---------:|----------:|
| Average width        |    151 m |    ~168 m |
| Formation time       |  1.25 hr |   ~1.13 hr |

Peak discharge, 2,000 draws per case:

| Case | Volume (m³) | Reference peak (m³/s) | Single estimate | Ensemble 5 / 50 / 95 % |
|---|---:|---:|---:|---:|
| Anson Lower Lagoon (2026) | 7.9 × 10⁴ | 122 (HEC-RAS model, not a measurement) | 122 | 57 / 113 / 209 |
| Lawn Lake Dam (1982) | 8.0 × 10⁵ | 510 | 326 | 152 / 295 / 523 |
| Teton Dam (1976) | 3.1 × 10⁸ | 50,000-80,000 | 106,000 | 40,000 / 94,000 / 179,000 |

These are comparisons, not proof of skill. The envelopes span a factor of
three to four, so containing a reference value is weak evidence. Lawn Lake is
at the upper edge of its envelope and falls outside it with slightly smaller
sigmas. The Anson reference is another model. Three cases cannot show that the
percentiles are calibrated.

See `tests/test_froehlich.py` for the assertions, and
`tests/test_hydrograph.py` for the end-to-end routing test.

Storage volumes read from `.inp` files are tested against volumes reported by
the EPA SWMM 5.2.4 engine (`tests/test_swmm.py`).

The `.out` binary reader is validated end-to-end against real engine
output: `examples/build_teton_pcswmm.py` writes a complete, runnable
`.inp` (breach hydrograph as `[INFLOWS]` routed down a trapezoidal
channel to a free outfall), and `tests/test_output_real_engine.py`
reads an EPA SWMM 5.2.4 `.out` produced from an earlier version of that
model, confirming the parsed
node depths, link flows, and outfall mass balance match the engine's own
`.rpt` summary. The same `.inp` opens and runs unchanged in PCSWMM
Professional 2D.

## Citing swmm-breach

If you use `swmm-breach` in published or regulatory work, please cite the
release you used. The preprint describes v0.8.0 or earlier, and its results
need the correction above:

> Flynn, M. B. (2026). *swmm-breach: Probabilistic dam-breach hydrograph
> forecasting integrated with EPA SWMM and PCSWMM.* EarthArXiv preprint
> 13032. https://eartharxiv.org/repository/view/13032/
>
> Flynn, M. B. (2026). *mf4633/swmm-breach* (state the version). Zenodo.
> https://doi.org/10.5281/zenodo.20172073

BibTeX:

```bibtex
@misc{flynn2026swmmbreach_preprint,
  author = {Flynn, Michael B.},
  title  = {swmm-breach: Probabilistic dam-breach hydrograph forecasting
            integrated with EPA SWMM and PCSWMM},
  year   = {2026},
  doi    = {10.31223/X59V0T},
  note   = {EarthArXiv preprint 13032},
  url    = {https://eartharxiv.org/repository/view/13032/}
}

@software{flynn2026swmmbreach_code,
  author    = {Flynn, Michael B.},
  title     = {mf4633/swmm-breach},
  version   = {state the version you used},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.20172073},
  url       = {https://github.com/mf4633/swmm-breach}
}
```

## Related tools (open core + pro)

| Tool | Role |
|------|------|
| [PE-Calc Dam Safety](https://pe-calc.com/dam-safety.html) | Free screening calculators: breach peak discharge (Froehlich/Xu-Zhang), hazard class, IDF |
| [PE-Calc Dam Breach](https://pe-calc.com/tools/dam-breach.html) | Quick Q<sub>p</sub> sanity check before full `swmm-breach` routing |
| [FieldHydro AR](https://pe-calc.com/field/) | Field verification + georeferenced inundation overlays for EAP exhibits |
| [hydro-tools](https://github.com/mf4633/hydro-tools) | Open Manning/HGL/Rational primitives mirrored in JS and Rust |
| [HydroComplete](https://hydrocomplete.com/) | Full stormwater modeling with provenance export (pro) |

`swmm-breach` produces the hydrograph; PE-Calc screens breach parameters; FieldHydro ties field marks to modeled inundation for defensible EAP updates.

## References

- Froehlich, D. C. (2008). "Embankment Dam Breach Parameters and Their
  Uncertainties." *Journal of Hydraulic Engineering* 134(12), 1708-1721.
- Wahl, T. L. (2004). "Uncertainty of Predictions of Embankment Dam
  Breach Parameters." *Journal of Hydraulic Engineering* 130(5), 389-397.

## License

MIT
