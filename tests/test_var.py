"""VaR and CVaR against hand-worked examples.

Historical fixture ``T`` has 20 observations. Sorted, the lowest are -0.10, -0.05, -0.03.
With linear interpolation the p-quantile sits at position p * (n - 1) = p * 19.
  p = 0.05 -> position 0.95, between -0.10 and -0.05: -0.10 + 0.95 * 0.05 = -0.0525
  p = 0.01 -> position 0.19: -0.10 + 0.19 * 0.05 = -0.0905
Only -0.10 lies at or below either quantile, so both CVaRs equal 0.10.

Parametric fixture ``Z`` = [0.01, -0.01, 0.01, -0.01] has mean 0 and sample standard
deviation sqrt(4 * 0.0001 / 3). Standard normal constants (tabulated values):
  z(0.95) = 1.6448536, z(0.99) = 2.3263479
  phi(z) / (1 - c): 2.0627128 at 95%, 2.6652142 at 99%
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

from portfolio_risk.errors import ConfigurationError
from portfolio_risk.var import (
    evt_cvar,
    evt_var,
    fit_tail,
    historical_cvar,
    historical_var,
    parametric_cvar,
    parametric_var,
)

TAIL = [-0.10, -0.05, -0.03, -0.02, -0.01, 0.00, 0.01, 0.02, 0.03, 0.04]
UPPER = [0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11, 0.12, 0.13, 0.14]
T = pd.Series(TAIL + UPPER)

SIGMA_Z = math.sqrt(4 * 0.0001 / 3)
Z = pd.Series([0.01, -0.01, 0.01, -0.01])


def test_historical_var_interpolates_between_order_statistics() -> None:
    assert historical_var(T, 0.95) == pytest.approx(0.0525)
    assert historical_var(T, 0.99) == pytest.approx(0.0905)


def test_historical_cvar_averages_the_tail() -> None:
    assert historical_cvar(T, 0.95) == pytest.approx(0.10)
    assert historical_cvar(T, 0.99) == pytest.approx(0.10)


def test_historical_cvar_with_several_tail_observations() -> None:
    # 101 evenly spaced returns from -0.05 to 0.05. The 5% quantile is the 6th smallest,
    # -0.045. The tail is -0.05 ... -0.045, whose mean is -0.285 / 6 = -0.0475.
    evenly_spaced = pd.Series(np.arange(-50, 51) / 1000)
    assert historical_var(evenly_spaced, 0.95) == pytest.approx(0.045)
    assert historical_cvar(evenly_spaced, 0.95) == pytest.approx(0.0475)


def test_historical_measures_ignore_observation_order() -> None:
    shuffled = T.sample(frac=1.0, random_state=3).reset_index(drop=True)
    assert historical_var(shuffled, 0.95) == pytest.approx(0.0525)
    assert historical_cvar(shuffled, 0.95) == pytest.approx(0.10)


def test_parametric_var_with_zero_mean() -> None:
    assert parametric_var(Z, 0.95) == pytest.approx(1.6448536 * SIGMA_Z)
    assert parametric_var(Z, 0.99) == pytest.approx(2.3263479 * SIGMA_Z)


def test_parametric_cvar_with_zero_mean() -> None:
    assert parametric_cvar(Z, 0.95) == pytest.approx(2.0627128 * SIGMA_Z)
    assert parametric_cvar(Z, 0.99) == pytest.approx(2.6652142 * SIGMA_Z)


def test_parametric_measures_subtract_the_mean() -> None:
    shifted = Z + 0.001
    assert parametric_var(shifted, 0.95) == pytest.approx(parametric_var(Z, 0.95) - 0.001)
    assert parametric_cvar(shifted, 0.95) == pytest.approx(parametric_cvar(Z, 0.95) - 0.001)


@pytest.mark.parametrize("confidence", [0.5, 0.4, 1.0, 1.5])
def test_confidence_outside_open_interval_is_rejected(confidence: float) -> None:
    for function in (historical_var, historical_cvar, parametric_var, parametric_cvar):
        with pytest.raises(ConfigurationError, match=r"between 0\.5 and 1"):
            function(T, confidence)


@given(
    st.lists(st.floats(min_value=-0.5, max_value=0.5), min_size=2, max_size=300),
    st.sampled_from([0.9, 0.95, 0.99]),
)
def test_cvar_is_at_least_var(values: list[float], confidence: float) -> None:
    returns = pd.Series(values)
    assert historical_cvar(returns, confidence) >= historical_var(returns, confidence) - 1e-12
    assert parametric_cvar(returns, confidence) >= parametric_var(returns, confidence) - 1e-12


@given(st.lists(st.floats(min_value=-0.5, max_value=0.5), min_size=2, max_size=300))
def test_higher_confidence_never_lowers_historical_var(values: list[float]) -> None:
    returns = pd.Series(values)
    assert historical_var(returns, 0.99) >= historical_var(returns, 0.95) - 1e-12


# -- extreme value theory ------------------------------------------------------------------------


def _gpd(shape: float, size: int, seed: int = 1) -> np.ndarray:
    """Draws from a generalized Pareto distribution with scale 1, by the inverse CDF."""
    u = np.random.default_rng(seed).random(size)
    return -np.log1p(-u) if shape == 0.0 else ((1.0 - u) ** (-shape) - 1.0) / shape


@pytest.mark.parametrize("shape", [0.25, 0.0, -0.2])
def test_tail_fit_recovers_the_shape(shape: float) -> None:
    losses = 0.01 * _gpd(shape, 40_000)
    tail = fit_tail(pd.Series(-losses), tail_share=0.5)
    assert tail is not None
    assert tail.shape == pytest.approx(shape, abs=0.03)
    # Beyond a threshold u the excess is again GPD, with scale beta + xi * u.
    assert tail.scale == pytest.approx(0.01 + shape * tail.threshold, rel=0.05)


def test_evt_var_and_cvar_match_the_exponential_by_hand() -> None:
    # Exponential losses with mean 1%: VaR_q = -0.01 ln(1 - q), and ES = VaR + 0.01.
    losses = np.random.default_rng(2).exponential(0.01, 50_000)
    tail = fit_tail(pd.Series(-losses))
    exact = -0.01 * math.log(0.01)
    assert evt_var(tail, 0.99) == pytest.approx(exact, rel=0.02)
    assert evt_cvar(tail, 0.99) == pytest.approx(exact + 0.01, rel=0.02)


def test_evt_gives_nan_when_it_cannot_estimate() -> None:
    few = pd.Series(np.linspace(-0.05, 0.05, 100))  # 10 losses beyond the 90% threshold
    assert fit_tail(few) is None
    assert math.isnan(evt_var(None, 0.99))
    tail = fit_tail(pd.Series(-np.random.default_rng(3).exponential(0.01, 5_000)))
    assert math.isnan(evt_var(tail, 0.85))  # not beyond the 90% threshold
    assert evt_var(tail, 0.95) > 0.0
