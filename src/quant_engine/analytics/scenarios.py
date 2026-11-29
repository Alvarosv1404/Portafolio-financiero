"""Proyecciones Monte Carlo por remuestreo de retornos históricos."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def bootstrap_portfolio_scenarios(
    returns: pd.Series,
    initial_value: float,
    horizon_days: int = 252,
    simulations: int = 2000,
    seed: int = 42,
) -> dict[str, Any]:
    """Simula escenarios del portafolio remuestreando retornos logarítmicos.

    Devuelve percentiles diarios y finales 5, 50 y 95, además de la
    probabilidad de que el valor final quede por debajo del capital inicial.
    """
    if initial_value <= 0:
        raise ValueError("initial_value debe ser mayor que cero.")
    if horizon_days < 1:
        raise ValueError("horizon_days debe ser al menos 1.")
    if simulations < 1:
        raise ValueError("simulations debe ser al menos 1.")
    historical = (
        returns.astype(float)
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
        .to_numpy(dtype=float)
    )
    if historical.size == 0:
        raise ValueError("Se necesita al menos un retorno histórico finito.")

    rng = np.random.default_rng(seed)
    sampled_returns = rng.choice(
        historical, size=(simulations, horizon_days), replace=True
    )
    try:
        with np.errstate(over="raise", invalid="raise"):
            paths = initial_value * np.exp(np.cumsum(sampled_returns, axis=1))
    except FloatingPointError as exc:
        raise ValueError("Los retornos producen valores fuera del rango numérico.") from exc
    if not np.isfinite(paths).all():
        raise ValueError("Los retornos producen valores fuera del rango numérico.")

    fan_values = np.percentile(paths, [5, 50, 95], axis=0)
    final_values = paths[:, -1]
    fan = [
        {
            "day": day + 1,
            "p05": round(float(fan_values[0, day]), 2),
            "p50": round(float(fan_values[1, day]), 2),
            "p95": round(float(fan_values[2, day]), 2),
            "range": [
                round(float(fan_values[0, day]), 2),
                round(float(fan_values[2, day]), 2),
            ],
        }
        for day in range(horizon_days)
    ]
    return {
        "initialValue": round(initial_value, 2),
        "horizonDays": horizon_days,
        "simulations": simulations,
        "probabilityOfLoss": round(float(np.mean(final_values < initial_value)), 4),
        "percentiles": {
            "p05": round(float(np.percentile(final_values, 5)), 2),
            "p50": round(float(np.percentile(final_values, 50)), 2),
            "p95": round(float(np.percentile(final_values, 95)), 2),
        },
        "fan": fan,
    }


__all__ = ["bootstrap_portfolio_scenarios"]
