"""Cálculos estadísticos básicos sobre precios y retornos."""

from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def to_log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Convierte precios positivos en retornos logarítmicos diarios."""
    if prices.empty:
        raise ValueError("La matriz de precios está vacía.")
    clean = prices.astype(float).where(prices > 0)
    returns = np.log(clean).diff()
    return returns.replace([np.inf, -np.inf], np.nan).dropna(how="all")


def annualized_mean(returns: pd.DataFrame) -> pd.Series:
    """Retorno medio anualizado (aritmético) por activo."""
    return returns.mean() * TRADING_DAYS


def annualized_covariance(returns: pd.DataFrame, shrinkage: float = 0.2) -> pd.DataFrame:
    """Covarianza anualizada con contracción hacia la diagonal.

    La contracción reduce el error de estimación cuando hay muchos activos
    y pocas observaciones. ``shrinkage=0`` devuelve la covarianza muestral.
    """
    if not 0 <= shrinkage < 1:
        raise ValueError("shrinkage debe estar entre 0 y 1.")
    sample = returns.cov() * TRADING_DAYS
    diagonal = pd.DataFrame(
        np.diag(np.diag(sample.to_numpy())),
        index=sample.index,
        columns=sample.columns,
    )
    return (1 - shrinkage) * sample + shrinkage * diagonal


def annualized_volatility(returns: pd.DataFrame | pd.Series) -> pd.Series | float:
    """Volatilidad anualizada."""
    return returns.std() * np.sqrt(TRADING_DAYS)


def annualized_return(index: pd.Series, periods: int = TRADING_DAYS) -> float:
    """Retorno anualizado (geométrico) de una serie de índice base 100."""
    if len(index) < 2:
        return 0.0
    total = float(index.iloc[-1] / index.iloc[0])
    if total <= 0:
        return 0.0
    years = (len(index) - 1) / periods
    if years <= 0:
        return 0.0
    return total ** (1 / years) - 1


def sharpe_ratio(annual_return: float, annual_volatility: float, risk_free: float) -> float:
    """Sharpe anualizado. Devuelve 0 si la volatilidad es nula."""
    if annual_volatility <= 0:
        return 0.0
    return (annual_return - risk_free) / annual_volatility


def max_drawdown(index: pd.Series) -> float:
    """Máxima caída desde un máximo previo, en negativo (ej. -0.18)."""
    if index.empty:
        return 0.0
    running_max = index.cummax()
    drawdown = index / running_max - 1
    return float(drawdown.min())


def _clean_risk_returns(returns: pd.Series) -> pd.Series:
    """Limpia retornos no finitos y exige al menos una observación."""
    clean = returns.astype(float).replace([np.inf, -np.inf], np.nan).dropna()
    if clean.empty:
        raise ValueError("Se necesita al menos un retorno finito para medir riesgo.")
    return clean


def _validate_confidence(confidence: float) -> None:
    """Valida que el nivel de confianza sea una probabilidad estricta."""
    if not 0 < confidence < 1:
        raise ValueError("confidence debe estar entre 0 y 1.")


def value_at_risk_historical(returns: pd.Series, confidence: float = 0.95) -> float:
    """Calcula el VaR histórico como pérdida positiva al nivel indicado."""
    _validate_confidence(confidence)
    clean = _clean_risk_returns(returns)
    tail_probability = round(1 - confidence, 12)
    quantile = float(np.quantile(clean, tail_probability, method="inverted_cdf"))
    return -quantile


def value_at_risk_parametric(returns: pd.Series, confidence: float = 0.95) -> float:
    """Calcula el VaR paramétrico suponiendo retornos normales."""
    _validate_confidence(confidence)
    clean = _clean_risk_returns(returns)
    z_score = NormalDist().inv_cdf(confidence)
    return float(z_score * clean.std(ddof=1) - clean.mean())


def conditional_value_at_risk(returns: pd.Series, confidence: float = 0.95) -> float:
    """Calcula el CVaR histórico como pérdida media en la cola adversa."""
    _validate_confidence(confidence)
    clean = _clean_risk_returns(returns)
    tail_probability = round(1 - confidence, 12)
    cutoff = float(np.quantile(clean, tail_probability, method="inverted_cdf"))
    return float(-clean[clean <= cutoff].mean())


def sortino_ratio(
    returns: pd.Series,
    risk_free: float = 0.0,
    periods: int = TRADING_DAYS,
) -> float:
    """Calcula el ratio Sortino anualizado usando la serie del portafolio."""
    clean = _clean_risk_returns(returns)
    if periods <= 0:
        raise ValueError("periods debe ser mayor que cero.")
    daily_target = risk_free / periods
    downside = np.minimum(clean - daily_target, 0.0)
    downside_deviation = float(np.sqrt(np.mean(downside**2) * periods))
    if downside_deviation <= 0:
        return 0.0
    return float((clean.mean() * periods - risk_free) / downside_deviation)


def calmar_ratio(index: pd.Series, periods: int = TRADING_DAYS) -> float:
    """Calcula Calmar como retorno anualizado dividido por el drawdown máximo."""
    drawdown = abs(max_drawdown(index))
    if drawdown <= 0:
        return 0.0
    return annualized_return(index, periods=periods) / drawdown


def year_to_date_return(index: pd.Series) -> float:
    """Retorno desde el último cierre del año anterior."""
    if len(index) < 2:
        return 0.0
    last_date = index.index[-1]
    previous = index[index.index < pd.Timestamp(year=last_date.year, month=1, day=1)]
    if previous.empty:
        return float(index.iloc[-1] / index.iloc[0] - 1)
    base = float(previous.iloc[-1])
    return float(index.iloc[-1] / base - 1)


def cumulative_index(returns: pd.Series, base: float = 100.0) -> pd.Series:
    """Convierte retornos diarios en un índice acumulado."""
    return (1 + returns.fillna(0)).cumprod() * base


def monthly_labels(index: pd.DatetimeIndex) -> list[str]:
    """Etiquetas mensuales cortas en español, con año si cambia."""
    months = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    labels: list[str] = []
    for date in index:
        label = months[date.month - 1]
        if date.month == 1 or not labels:
            label = f"{label} {date.year % 100:02d}"
        labels.append(label)
    return labels


__all__ = [
    "TRADING_DAYS",
    "annualized_covariance",
    "annualized_mean",
    "annualized_return",
    "annualized_volatility",
    "calmar_ratio",
    "conditional_value_at_risk",
    "cumulative_index",
    "max_drawdown",
    "monthly_labels",
    "sharpe_ratio",
    "sortino_ratio",
    "to_log_returns",
    "value_at_risk_historical",
    "value_at_risk_parametric",
    "year_to_date_return",
]
