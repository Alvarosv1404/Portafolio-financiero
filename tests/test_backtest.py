from __future__ import annotations

import importlib

import numpy as np
import pandas as pd
import pytest

from quant_engine.analytics.backtest import walk_forward_backtest
from quant_engine import service

api_app = importlib.import_module("quant_engine.api.app")


def synthetic_prices(rows: int = 180, seed: int = 29) -> pd.DataFrame:
    """Genera precios reproducibles para activos y benchmark."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2022-01-03", periods=rows)
    returns = rng.normal(0.0004, 0.012, size=(rows, 4))
    prices = 100 * np.exp(np.cumsum(returns, axis=0))
    return pd.DataFrame(prices, index=dates, columns=["AAA", "BBB", "CCC", "SPY"])


def test_walk_forward_compares_profiles_and_benchmarks() -> None:
    """Comprueba métricas, curvas y benchmarks del resultado."""
    prices = synthetic_prices()
    result = walk_forward_backtest(prices, window=40, max_weight=0.6)
    without_costs = walk_forward_backtest(
        prices, window=40, transaction_cost=0.0, max_weight=0.6
    )

    strategies = {strategy["key"]: strategy for strategy in result["strategies"]}
    assert set(strategies) == {
        "bajo_riesgo",
        "moderado",
        "ideal",
        "riesgoso",
        "total",
        "spy",
        "equal_weight",
    }
    assert result["settings"]["window"] == 40
    assert result["settings"]["transactionCost"] == 0.001
    assert len(result["series"]) > 2
    equal_weight = strategies["equal_weight"]
    equal_weight_without_costs = next(
        item for item in without_costs["strategies"] if item["key"] == "equal_weight"
    )
    assert (
        equal_weight["curve"][1]["value"]
        < equal_weight_without_costs["curve"][1]["value"]
    )
    for strategy in strategies.values():
        assert len(strategy["curve"]) == len(result["series"])
        assert strategy["annualizedReturn"] == round(strategy["annualizedReturn"], 4)
        assert strategy["volatility"] >= 0
        assert strategy["maxDrawdown"] <= 0
        assert strategy["turnover"] > 0


def test_rebalance_weights_do_not_use_future_prices() -> None:
    """Verifica que los pesos iniciales no cambien al alterar todos los precios futuros."""
    prices = synthetic_prices()
    options = {"window": 40, "transaction_cost": 0.0, "max_weight": 0.6}
    original = walk_forward_backtest(prices, **options)
    first_rebalance = original["strategies"][0]["rebalances"][0]

    modified_prices = prices.copy()
    future = modified_prices.index >= pd.Timestamp(first_rebalance["date"])
    modified_prices.loc[future, ["AAA", "BBB", "CCC"]] *= [0.5, 1.8, 1.2]
    changed_future = walk_forward_backtest(modified_prices, **options)

    for key in ("bajo_riesgo", "moderado", "ideal", "riesgoso", "total"):
        original_rebalance = next(
            item for item in original["strategies"] if item["key"] == key
        )["rebalances"][0]
        changed_rebalance = next(
            item for item in changed_future["strategies"] if item["key"] == key
        )["rebalances"][0]
        assert changed_rebalance == original_rebalance


def test_walk_forward_validates_history_and_costs() -> None:
    """Rechaza configuraciones incapaces de producir un backtest válido."""
    prices = synthetic_prices()

    with pytest.raises(ValueError, match="historial"):
        walk_forward_backtest(prices, window=len(prices))

    with pytest.raises(ValueError, match="transaction_cost"):
        walk_forward_backtest(prices, window=40, transaction_cost=-0.01)


def test_backtest_api_forwards_options(monkeypatch) -> None:
    """Comprueba que el endpoint propague parámetros y normalice tickers."""
    monkeypatch.setattr(api_app, "build_backtest", lambda **options: options)

    result = api_app.backtest(
        tickers="aaa, bbb",
        start="2022-01-01",
        end="2023-01-01",
        window=60,
        rebalance_months=3,
        transaction_cost=0.002,
        max_weight=0.5,
        risk_free=0.03,
    )

    assert result == {
        "tickers": ["AAA", "BBB"],
        "start": "2022-01-01",
        "end": "2023-01-01",
        "window": 60,
        "rebalance_months": 3,
        "transaction_cost": 0.002,
        "max_weight": 0.5,
        "risk_free": 0.03,
    }


def test_service_fetches_benchmark_and_forwards_backtest_options(monkeypatch) -> None:
    """Comprueba la selección de tickers y opciones del servicio."""
    captured: dict[str, object] = {}

    def fake_fetch(tickers: list[str], start: str, end: str) -> pd.DataFrame:
        captured["tickers"] = tickers
        captured["start"] = start
        captured["end"] = end
        return pd.DataFrame(columns=tickers)

    def fake_backtest(prices: pd.DataFrame, **options: object) -> dict[str, object]:
        captured["prices"] = prices
        captured["options"] = options
        return {"result": "ok"}

    monkeypatch.setattr(service, "fetch_prices", fake_fetch)
    monkeypatch.setattr(service, "walk_forward_backtest", fake_backtest)

    result = service.build_backtest(
        tickers=["aaa", "bbb", "spy"],
        start="2022-01-01",
        end="2023-01-01",
        window=60,
        rebalance_months=3,
        transaction_cost=0.002,
    )

    assert result == {"result": "ok"}
    assert captured["tickers"] == ["AAA", "BBB", "SPY"]
    assert captured["start"] == "2022-01-01"
    assert captured["end"] == "2023-01-01"
    assert captured["options"] == {
        "window": 60,
        "rebalance_months": 3,
        "transaction_cost": 0.002,
        "max_weight": 0.18,
        "risk_free": 0.04,
        "benchmark": "SPY",
    }
