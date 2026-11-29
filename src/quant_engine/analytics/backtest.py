"""Backtest walk-forward con rebalanceo y costos de transacción."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .optimization import (
    efficient_frontier,
    max_return_weights,
    max_sharpe_weights,
    min_variance_weights,
    target_volatility_weights,
)
from .stats import (
    annualized_covariance,
    annualized_mean,
    annualized_return,
    annualized_volatility,
    max_drawdown,
    sharpe_ratio,
)

PROFILE_LABELS = {
    "bajo_riesgo": "Bajo riesgo",
    "moderado": "Moderado",
    "ideal": "Ideal",
    "riesgoso": "Riesgoso",
    "total": "Total",
}


def _moderate_weights(
    expected_returns: pd.Series,
    covariance: pd.DataFrame,
    max_weight: float,
) -> pd.Series:
    """Calcula el perfil moderado al punto medio de una frontera eficiente."""
    frontier = efficient_frontier(
        expected_returns, covariance, max_weight=max_weight, points=15
    )
    if not frontier:
        return min_variance_weights(expected_returns, covariance, max_weight=max_weight)
    target_volatility = float(np.median([point["risk"] for point in frontier]))
    return target_volatility_weights(
        expected_returns,
        covariance,
        target_vol=target_volatility,
        max_weight=max_weight,
    )


def _weights_by_profile(
    historical_returns: pd.DataFrame,
    max_weight: float,
    risk_free: float,
) -> dict[str, pd.Series]:
    """Estima pesos de todos los perfiles usando exclusivamente la ventana pasada."""
    expected_returns = annualized_mean(historical_returns)
    covariance = annualized_covariance(historical_returns)
    effective_max = max(max_weight, 1 / len(expected_returns))
    profiles = {
        "bajo_riesgo": min_variance_weights(
            expected_returns, covariance, max_weight=effective_max
        ),
        "moderado": _moderate_weights(
            expected_returns, covariance, max_weight=effective_max
        ),
        "ideal": max_sharpe_weights(
            expected_returns, covariance, risk_free=risk_free, max_weight=effective_max
        ),
        "riesgoso": max_return_weights(
            expected_returns, covariance, max_weight=effective_max
        ),
    }
    active = pd.concat(profiles.values(), axis=1).max(axis=1) > 0.001
    total_weights = pd.concat(profiles.values(), axis=1).mean(axis=1).loc[active]
    profiles["total"] = total_weights / total_weights.sum()
    return profiles


def _strategy_summary(
    key: str,
    label: str,
    values: list[float],
    daily_returns: list[float],
    turnover: float,
    rebalances: list[dict[str, Any]],
    dates: list[pd.Timestamp],
    risk_free: float,
) -> dict[str, Any]:
    """Resume curva y métricas anualizadas de una estrategia."""
    curve = pd.Series(values, index=dates, dtype=float)
    returns = pd.Series(daily_returns, dtype=float)
    annual_return = annualized_return(curve)
    volatility = float(annualized_volatility(returns)) if len(returns) > 1 else 0.0
    return {
        "key": key,
        "name": label,
        "annualizedReturn": round(annual_return, 4),
        "volatility": round(volatility, 4),
        "sharpe": round(sharpe_ratio(annual_return, volatility, risk_free), 2),
        "maxDrawdown": round(max_drawdown(curve), 4),
        "turnover": round(turnover, 4),
        "curve": [
            {"date": timestamp.date().isoformat(), "value": round(value, 2)}
            for timestamp, value in zip(dates, values)
        ],
        "rebalances": rebalances,
    }


def walk_forward_backtest(
    prices: pd.DataFrame,
    window: int = 252,
    rebalance_months: int = 1,
    transaction_cost: float = 0.001,
    max_weight: float = 0.18,
    risk_free: float = 0.04,
    benchmark: str = "SPY",
) -> dict[str, Any]:
    """Simula perfiles con datos pasados, rebalanceo periódico y costos explícitos.

    Los pesos que se aplican en una fecha se estiman con las ``window`` filas
    anteriores; nunca se incluye el retorno del día de rebalanceo en la ventana.
    """
    if window < 2:
        raise ValueError("window debe ser al menos 2.")
    if rebalance_months < 1:
        raise ValueError("rebalance_months debe ser al menos 1.")
    if transaction_cost < 0:
        raise ValueError("transaction_cost no puede ser negativo.")
    if not 0 < max_weight <= 1:
        raise ValueError("max_weight debe estar entre 0 y 1.")
    if not 0 <= risk_free <= 1:
        raise ValueError("risk_free debe estar entre 0 y 1.")
    if benchmark not in prices.columns:
        raise ValueError(f"No se encontró el benchmark {benchmark}.")

    tickers = [ticker for ticker in prices.columns if ticker != benchmark]
    if len(tickers) < 2:
        raise ValueError("Se necesitan al menos dos activos además del benchmark.")
    clean_prices = prices.loc[:, [*tickers, benchmark]].astype(float).sort_index()
    clean_prices = clean_prices.where(clean_prices > 0).ffill(limit=5).dropna(how="any")
    asset_returns = clean_prices[tickers].pct_change(fill_method=None).dropna()
    benchmark_returns = clean_prices[benchmark].pct_change(fill_method=None).reindex(
        asset_returns.index
    )
    if len(asset_returns) <= window:
        raise ValueError("Se necesita más historial que el tamaño de la ventana.")
    if not np.isfinite(asset_returns.to_numpy()).all() or benchmark_returns.isna().any():
        raise ValueError("Los retornos contienen datos faltantes o no finitos.")

    strategy_keys = list(PROFILE_LABELS)
    states: dict[str, dict[str, Any]] = {
        key: {
            "nav": 100.0,
            "weights": pd.Series(0.0, index=tickers),
            "values": [100.0],
            "returns": [],
            "turnover": 0.0,
            "rebalances": [],
        }
        for key in strategy_keys
    }
    equal_key = "equal_weight"
    states[equal_key] = {
        "nav": 100.0,
        "weights": pd.Series(0.0, index=tickers),
        "values": [100.0],
        "returns": [],
        "turnover": 0.0,
        "rebalances": [],
    }
    benchmark_key = "spy"
    states[benchmark_key] = {
        "nav": 100.0,
        "weights": pd.Series(dtype=float),
        "values": [100.0],
        "returns": [],
        "turnover": 1.0,
        "rebalances": [],
    }

    dates = [asset_returns.index[window - 1]]
    last_rebalance_month: int | None = None
    for position in range(window, len(asset_returns)):
        date = asset_returns.index[position]
        previous_nav = {key: state["nav"] for key, state in states.items()}
        month_number = date.year * 12 + date.month
        should_rebalance = (
            last_rebalance_month is None
            or month_number - last_rebalance_month >= rebalance_months
        )
        if should_rebalance:
            historical = asset_returns.iloc[position - window : position]
            profile_weights = _weights_by_profile(historical, max_weight, risk_free)
            profile_weights[equal_key] = pd.Series(1 / len(tickers), index=tickers)
            for key, target in profile_weights.items():
                state = states[key]
                target = target.reindex(tickers, fill_value=0.0)
                turnover = float((target - state["weights"]).abs().sum())
                state["turnover"] += turnover * state["nav"] / 100
                state["nav"] *= max(1 - transaction_cost * turnover, 0.0)
                state["weights"] = target
                state["rebalances"].append(
                    {
                        "date": date.date().isoformat(),
                        "weights": {
                            ticker: round(float(weight), 6)
                            for ticker, weight in target.items()
                            if weight > 1e-8
                        },
                    }
                )
            states[benchmark_key]["nav"] *= 1 - transaction_cost
            states[benchmark_key]["rebalances"].append(
                {"date": date.date().isoformat(), "weights": {benchmark: 1.0}}
            )
            last_rebalance_month = month_number

        day_returns = asset_returns.iloc[position]
        benchmark_return = float(benchmark_returns.iloc[position])
        for key, state in states.items():
            if key == benchmark_key:
                net_return = benchmark_return
            else:
                weights = state["weights"]
                portfolio_return = float(weights @ day_returns)
                net_return = portfolio_return
                denominator = 1 + portfolio_return
                if denominator > 0:
                    state["weights"] = weights * (1 + day_returns) / denominator
            state["nav"] *= 1 + net_return
            state["returns"].append(state["nav"] / previous_nav[key] - 1)
            state["values"].append(state["nav"])
        dates.append(date)

    labels = {
        **PROFILE_LABELS,
        equal_key: "Pesos iguales",
        benchmark_key: f"S&P 500 ({benchmark})",
    }
    summaries = [
        _strategy_summary(
            key=key,
            label=labels[key],
            values=states[key]["values"],
            daily_returns=states[key]["returns"],
            turnover=states[key]["turnover"],
            rebalances=states[key]["rebalances"],
            dates=dates,
            risk_free=risk_free,
        )
        for key in [*strategy_keys, benchmark_key, equal_key]
    ]
    curve_lookup = {item["key"]: item["curve"] for item in summaries}
    series_by_date = []
    for position, date in enumerate(dates):
        point = {"date": date.date().isoformat()}
        point.update(
            {key: values[position]["value"] for key, values in curve_lookup.items()}
        )
        series_by_date.append(point)
    return {
        "settings": {
            "window": window,
            "rebalanceMonths": rebalance_months,
            "transactionCost": transaction_cost,
            "benchmark": benchmark,
            "start": dates[0].date().isoformat(),
            "end": dates[-1].date().isoformat(),
        },
        "series": series_by_date,
        "strategies": summaries,
    }


__all__ = ["walk_forward_backtest"]
