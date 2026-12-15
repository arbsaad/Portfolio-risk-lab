"""Suggested weights against hand-worked cases and the conditions that define them."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from portfolio_risk.errors import DataValidationError
from portfolio_risk.exposure import risk_contributions
from portfolio_risk.suggest import minimum_variance_weights, risk_parity_weights


def cov(matrix: list[list[float]], names: str = "ABCD") -> pd.DataFrame:
    labels = list(names[: len(matrix)])
    return pd.DataFrame(matrix, index=labels, columns=labels)


# Uncorrelated assets with variances 1 and 4 (volatilities 1 and 2).
# Minimum variance: w ~ 1 / variance = (1, 1/4), so (0.8, 0.2).
# Equal risk: w ~ 1 / volatility = (1, 1/2), so (2/3, 1/3).
DIAGONAL = cov([[1.0, 0.0], [0.0, 4.0]])


def test_minimum_variance_matches_inverse_variance_when_uncorrelated() -> None:
    assert minimum_variance_weights(DIAGONAL).tolist() == pytest.approx([0.8, 0.2], abs=1e-9)


def test_risk_parity_matches_inverse_volatility_when_uncorrelated() -> None:
    assert risk_parity_weights(DIAGONAL).tolist() == pytest.approx([2 / 3, 1 / 3], abs=1e-9)


def test_minimum_variance_stays_long_only() -> None:
    # Volatilities 1 and 2, correlation 0.9 (covariance 1.8). Unconstrained, the first weight
    # would be (4 - 1.8) / (1 + 4 - 3.6) = 1.57 and the second negative; long-only it is (1, 0).
    weights = minimum_variance_weights(cov([[1.0, 1.8], [1.8, 4.0]]))
    assert weights.tolist() == pytest.approx([1.0, 0.0], abs=1e-9)


def test_suggestions_hold_their_defining_conditions_on_real_looking_data() -> None:
    rng = np.random.default_rng(3)
    returns = pd.DataFrame(
        rng.normal(0, 0.01, (500, 4)) @ rng.normal(0, 1, (4, 4)), columns=list("ABCD")
    )
    sigma = returns.cov()
    parity = risk_parity_weights(sigma)
    assert parity.sum() == pytest.approx(1.0)
    assert risk_contributions(sigma, parity).tolist() == pytest.approx([0.25] * 4, abs=1e-8)
    least = minimum_variance_weights(sigma)
    assert least.sum() == pytest.approx(1.0)
    assert (least >= 0).all()
    # No other long-only mix has lower variance: check against many random ones.
    floor = float(least @ sigma @ least)
    for trial in rng.dirichlet(np.ones(4), 2000):
        assert float(trial @ sigma.to_numpy() @ trial) >= floor - 1e-15


def test_zero_variance_is_rejected() -> None:
    with pytest.raises(DataValidationError, match="non-zero variances"):
        risk_parity_weights(cov([[0.0, 0.0], [0.0, 1.0]]))
