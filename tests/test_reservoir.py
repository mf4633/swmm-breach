"""Tests for storage curve and breach outflow helpers."""

import numpy as np
import pytest

from swmm_breach.reservoir import StorageCurve, trapezoidal_breach_outflow


def test_storage_curve_round_trip():
    sc = StorageCurve(
        stage_m=np.array([0.0, 1.0, 2.0, 3.0]),
        volume_m3=np.array([0.0, 100.0, 400.0, 900.0]),
    )
    assert sc.volume_at(2.0) == pytest.approx(400.0)
    assert sc.stage_at(400.0) == pytest.approx(2.0)


def test_storage_curve_rejects_non_monotonic():
    with pytest.raises(ValueError):
        StorageCurve(
            stage_m=np.array([0.0, 1.0, 0.5]),
            volume_m3=np.array([0.0, 100.0, 50.0]),
        )


def test_breach_outflow_zero_or_negative_head():
    assert trapezoidal_breach_outflow(0.0, 10.0, 1.0) == 0.0
    assert trapezoidal_breach_outflow(-1.0, 10.0, 1.0) == 0.0


def test_breach_outflow_grows_monotonically_with_head():
    qs = [trapezoidal_breach_outflow(h, 10.0, 1.0) for h in (1.0, 2.0, 3.0, 5.0)]
    assert qs == sorted(qs)
    assert all(q > 0 for q in qs)


def test_breach_outflow_grows_with_bottom_width():
    q_narrow = trapezoidal_breach_outflow(2.0, 5.0, 1.0)
    q_wide = trapezoidal_breach_outflow(2.0, 50.0, 1.0)
    assert q_wide > q_narrow


def test_breach_outflow_matches_critical_flow_theory():
    """Broad-crested critical flow: (2/3)^1.5 sqrt(g) for a rectangle and
    (16/25) sqrt(2g/5) z for a triangle."""
    g = 9.80665
    cw = (2 / 3) ** 1.5 * g ** 0.5
    rect = trapezoidal_breach_outflow(2.0, 10.0, 0.0, weir_coefficient=cw)
    assert rect == pytest.approx(cw * 10.0 * 2.0 ** 1.5)
    tri = trapezoidal_breach_outflow(2.0, 0.0, 1.5, weir_coefficient=cw)
    assert tri == pytest.approx(16 / 25 * (2 * g / 5) ** 0.5 * 1.5 * 2.0 ** 2.5)
