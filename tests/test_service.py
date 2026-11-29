from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from quant_engine import service


@pytest.fixture()
def synthetic_market() -> pd.DataFrame:
    dates = pd.bdate_range("2023-01-02", periods=420)
    rng = np.random.default_rng(11)
    columns = ["AAPL", "MSFT", "NVDA", "JPM", "SPY"]
    returns = rng.normal(0.0003, 0.009, size=(len(dates), len(columns)))
    prices = 100 * np.exp(np.cumsum(returns, axis=0))
    return pd.DataFrame(prices, index=dates, columns=columns)


def test_build_dashboard_with_injected_prices(monkeypatch, synthetic_market, tmp_path) -> None:
    monkeypatch.setattr(service, "fetch_prices", lambda tickers, start, end: synthetic_market)
    monkeypatch.setattr(service, "_cache_file", lambda: tmp_path / "dashboard.json")
    service._CACHE.clear()

    payload = service.build_dashboard(
        tickers=["AAPL", "MSFT", "NVDA", "JPM"],
        max_weight=0.4,
        refresh=True,
    )

    assert payload["meta"]["isLive"] is True
    assert payload["meta"]["universeSize"] == 4
    assert payload["metrics"]["universeSize"] == 4
    assert payload["metrics"]["portfolioValue"] > 0
    assert payload["scenarios"]["horizonDays"] == 252
    assert payload["scenarios"]["percentiles"]["p05"] <= payload["scenarios"]["percentiles"]["p50"]
    assert payload["scenarios"]["percentiles"]["p50"] <= payload["scenarios"]["percentiles"]["p95"]
    assert 0 <= payload["scenarios"]["probabilityOfLoss"] <= 1
    assert payload["metrics"]["valueAtRisk95Historical"] >= 0
    assert payload["metrics"]["valueAtRisk95Parametric"] >= 0
    assert (
        payload["metrics"]["conditionalValueAtRisk95"]
        >= payload["metrics"]["valueAtRisk95Historical"]
    )
    assert isinstance(payload["metrics"]["sortino"], float)
    assert isinstance(payload["metrics"]["calmar"], float)
    assert payload["performance"]
    assert abs(sum(row["weight"] for row in payload["assets"]) - 100) < 0.6
    assert payload["auditChecks"]
    assert payload["auditSummary"]["coverage"] > 0
    assert payload["forecast"]["series"]
    assert payload["frontier"]
    assert payload["assetRiskReturn"]
    assert payload["allocation"]
    assert payload["optimization"]["positions"] >= 1
    assert "in-sample" in " ".join(payload["meta"]["warnings"])
    assert all(
        row["weight"] == round(row["weight"], 2)
        and row["annualReturn"] == round(row["annualReturn"], 2)
        for row in payload["assets"]
    )
    assert all(
        weight == round(weight, 2)
        for profile in payload["meta"]["profiles"].values()
        for weight in profile["weights"].values()
    )


def test_dashboard_rejects_empty_universe() -> None:
    with pytest.raises(ValueError):
        service.build_dashboard(tickers=[], refresh=True)


def test_profile_metrics_use_weighted_covariance() -> None:
    expected_returns = pd.Series({"A": 0.10, "B": 0.20})
    covariance = pd.DataFrame(
        [[0.04, 0.01], [0.01, 0.09]],
        index=expected_returns.index,
        columns=expected_returns.index,
    )
    weights = pd.Series({"A": 0.25, "B": 0.75})

    summary = service._profile_summary(weights, expected_returns, covariance, risk_free=0.02)

    expected_return = 0.25 * 0.10 + 0.75 * 0.20
    expected_volatility = np.sqrt(
        0.25**2 * 0.04 + 2 * 0.25 * 0.75 * 0.01 + 0.75**2 * 0.09
    )
    assert summary["expectedReturn"] == pytest.approx(expected_return)
    assert summary["volatility"] == pytest.approx(expected_volatility, abs=0.00005)
    assert summary["sharpe"] == pytest.approx(
        (expected_return - 0.02) / expected_volatility, abs=0.01
    )
