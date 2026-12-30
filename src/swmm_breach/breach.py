"""Core breach data structures used across the package."""

from dataclasses import dataclass
from enum import Enum
from typing import Tuple


class FailureMode(Enum):
    """Embankment-dam breach failure mode."""

    OVERTOPPING = "overtopping"
    PIPING = "piping"


@dataclass(frozen=True)
class BreachGeometry:
    """Final geometry of a developed embankment-dam breach.

    All lengths in metres, time in seconds.

    Attributes
    ----------
    bottom_width_m
        Width at the base of the trapezoidal breach.  This is NOT the
        average width B_avg that the Froehlich regressions predict; see
        :func:`section_from_average_width`.
    height_m
        Vertical extent of the breach, crest down to invert.
    side_slope_h_per_v
        Side slope expressed as horizontal per vertical (H:V).
    formation_time_s
        Time from breach initiation to fully developed geometry (t_f).
    invert_elevation_m
        Final breach invert elevation (crest_elevation - height).
    """

    bottom_width_m: float
    height_m: float
    side_slope_h_per_v: float
    formation_time_s: float
    invert_elevation_m: float

    @property
    def average_width_m(self) -> float:
        """Width at mid-height, the B_avg of the breach regressions."""
        return self.bottom_width_m + self.side_slope_h_per_v * self.height_m


def section_from_average_width(
    average_width_m: float, height_m: float, side_slope_h_per_v: float
) -> Tuple[float, float]:
    """Bottom width and side slope of a breach with the given average width.

    For a trapezoid, ``B_bottom = B_avg - z * h``.  When the average width is
    too small for the side slope (``B_avg < z * h``) the section becomes a
    triangle of the same height and average width: zero bottom width and a
    steeper side slope ``B_avg / h``.
    """
    bottom = average_width_m - side_slope_h_per_v * height_m
    if bottom >= 0.0:
        return bottom, side_slope_h_per_v
    return 0.0, average_width_m / height_m
