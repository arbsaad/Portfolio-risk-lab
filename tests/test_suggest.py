"""Suggested weights against hand-worked cases and the conditions that define them."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from portfolio_risk.errors import DataValidationError
from portfolio_risk.exposure import risk_contributions
from portfolio_risk.suggest import (
    minimum_variance_weights,
    risk_parity_weights,
    shrunk_covariance,
)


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


def test_a_weight_cap_is_respected_and_binds_where_it_should() -> None:
    # Uncorrelated variances 1, 4, 4: uncapped weights are 2/3, 1/6, 1/6. With a 50% cap the
    # first asset sits at the cap and the rest is split equally: 0.5, 0.25, 0.25.
    cov = pd.DataFrame(np.diag([1.0, 4.0, 4.0]), index=list("ABC"), columns=list("ABC"))
    assert minimum_variance_weights(cov).to_numpy() == pytest.approx(
        [2 / 3, 1 / 6, 1 / 6], abs=1e-6
    )
    capped = minimum_variance_weights(cov, max_weight=0.5)
    assert capped.to_numpy() == pytest.approx([0.5, 0.25, 0.25], abs=1e-6)
    with pytest.raises(DataValidationError, match="between 33%"):
        minimum_variance_weights(cov, max_weight=0.2)


def test_shrinkage_matches_the_ledoit_wolf_formula_term_by_term() -> None:
    rng = np.random.default_rng(0)
    x = rng.standard_normal((40, 6)) * [1.0, 2.0, 1.0, 3.0, 1.0, 1.0]
    shrunk, delta = shrunk_covariance(pd.DataFrame(x))
    t, n = x.shape
    c = x - x.mean(axis=0)
    s = c.T @ c / t
    m = np.trace(s) / n

    def norm(a: np.ndarray) -> float:
        return float(np.trace(a @ a.T)) / n

    d2 = norm(s - m * np.eye(n))
    b2 = min(sum(norm(np.outer(row, row) - s) for row in c) / t**2, d2)
    assert delta == pytest.approx(b2 / d2)
    assert shrunk.to_numpy() == pytest.approx(delta * m * np.eye(n) + (1 - delta) * s)
    assert 0.0 < delta < 1.0


def test_shrinkage_grows_when_history_is_short() -> None:
    rng = np.random.default_rng(1)
    long = rng.standard_normal((2000, 5)) @ np.diag([1.0, 2.0, 3.0, 4.0, 5.0])
    assert shrunk_covariance(pd.DataFrame(long[:20]))[1] > shrunk_covariance(pd.DataFrame(long))[1]
