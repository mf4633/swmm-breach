# Tutorials

Three case studies comparing `swmm-breach` with reference peaks, in order of
scale.

| Tutorial | Volume (m³) | Reference | Mode |
|---|---:|---|---|
| [Anson Lower Lagoon (2026)](anson.md) | 7.9 × 10⁴ | HEC-RAS 6.6 2D | Piping at NP |
| [Lawn Lake Dam (1982)](lawn-lake.md) | 8.0 × 10⁵ | Jarrett & Costa USGS | Piping at full pool |
| [Teton Dam (1976)](teton.md) | 3.1 × 10⁸ | Wahl (2004) compilation | Piping at NP |

Each tutorial reproduces the full workflow end-to-end with the same code
patterns used in the package's automated test suite.

In the figures, the shaded band is the 5-95 % range of flow **at each moment**.
The "Peak Q" percentiles in the text are of each run's own peak, whenever it
occurs, so they are higher than the top of the band.
