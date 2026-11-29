"""Proveedor de cierres históricos desde archivos Excel y CSV."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .base_provider import DataProvider

DATE_COLUMNS = {"date", "fecha"}
TICKER_COLUMNS = {"ticker", "ticket", "symbol", "símbolo", "simbolo"}
CLOSE_COLUMNS = {"close", "cierre", "precio_cierre", "close_price"}
FIELD_CLOSE_VALUES = {"close", "cierre", "adj close", "adjusted close"}


class ExcelCSVProvider(DataProvider):
    """Lee precios de cierre por ticker y fecha desde un archivo local."""

    def __init__(self, path: str | Path) -> None:
        """Inicializa el proveedor con la ruta del archivo fuente."""
        self.path = Path(path)

    def _read_file(self) -> pd.DataFrame:
        """Carga el archivo según su extensión y rechaza formatos no admitidos."""
        suffix = self.path.suffix.lower()
        if suffix == ".csv":
            return pd.read_csv(self.path)
        if suffix in {".xlsx", ".xlsm"}:
            return pd.read_excel(self.path, engine="openpyxl")
        if suffix == ".xls":
            return pd.read_excel(self.path, engine="xlrd")
        raise ValueError("El archivo debe tener extensión .csv, .xlsx, .xlsm o .xls.")

    def llamar_precios(
        self, tickets: list[str], start: str, end: str
    ) -> pd.DataFrame:
        """Devuelve cierres ordenados con fecha como índice y ticker como columna."""
        requested = list(dict.fromkeys(ticket.strip().upper() for ticket in tickets if ticket.strip()))
        if not requested:
            raise ValueError("Debes indicar al menos un ticker.")
        try:
            start_date = pd.Timestamp(start).normalize()
            end_date = pd.Timestamp(end).normalize()
        except (TypeError, ValueError) as exc:
            raise ValueError("start y end deben ser fechas válidas.") from exc
        if start_date > end_date:
            raise ValueError("start no puede ser posterior a end.")

        frame = self._read_file()
        normalized = [str(column).strip().lower() for column in frame.columns]
        if len(set(normalized)) != len(normalized):
            raise ValueError("El archivo contiene nombres de columnas duplicados.")
        column_map = dict(zip(normalized, frame.columns))
        date_column = next((column_map[name] for name in DATE_COLUMNS if name in column_map), None)
        if date_column is None:
            raise ValueError("Falta la columna obligatoria date o fecha.")

        ticker_column = next(
            (column_map[name] for name in TICKER_COLUMNS if name in column_map), None
        )
        close_column = next(
            (column_map[name] for name in CLOSE_COLUMNS if name in column_map), None
        )
        if ticker_column is not None and close_column is not None:
            prices = frame[[date_column, ticker_column, close_column]].copy()
            prices.columns = ["date", "ticker", "close"]
        elif ticker_column is not None and {"field", "value"} <= set(column_map):
            prices = frame[
                [date_column, ticker_column, column_map["field"], column_map["value"]]
            ].copy()
            prices.columns = ["date", "ticker", "field", "close"]
            prices["field"] = prices["field"].astype(str).str.strip().str.lower()
            prices = prices[prices["field"].isin(FIELD_CLOSE_VALUES)].drop(columns="field")
            if prices.empty:
                raise ValueError("El archivo no contiene filas con field=close o field=cierre.")
        else:
            available = {
                str(column).strip().upper(): column
                for column in frame.columns
                if column != date_column
            }
            missing_columns = [ticket for ticket in requested if ticket not in available]
            if missing_columns:
                raise ValueError(
                    "Faltan columnas de cierre para: " + ", ".join(missing_columns)
                )
            prices = frame[[date_column, *(available[ticket] for ticket in requested)]].melt(
                id_vars=[date_column], var_name="ticker", value_name="close"
            )
            prices = prices.rename(columns={date_column: "date"})

        prices["date"] = pd.to_datetime(prices["date"], errors="coerce")
        if prices["date"].isna().any():
            raise ValueError("La columna de fechas contiene valores inválidos.")
        prices["date"] = prices["date"].dt.normalize()
        prices["ticker"] = prices["ticker"].astype(str).str.strip().str.upper()
        prices["close"] = pd.to_numeric(prices["close"], errors="coerce")
        valid_close = np.isfinite(prices["close"].to_numpy(dtype=float)) & (prices["close"] > 0)
        if not valid_close.all():
            raise ValueError("Los cierres deben ser numéricos, finitos y mayores que cero.")

        prices = prices[
            prices["ticker"].isin(requested)
            & prices["date"].between(start_date, end_date, inclusive="both")
        ]
        if prices.empty:
            raise ValueError("No hay cierres para esos tickers dentro del rango solicitado.")
        if prices.duplicated(["date", "ticker"]).any():
            raise ValueError("Hay fechas duplicadas para uno o más tickers.")
        missing_tickers = sorted(set(requested) - set(prices["ticker"]))
        if missing_tickers:
            raise ValueError("No hay cierres para: " + ", ".join(missing_tickers))

        result = prices.pivot(index="date", columns="ticker", values="close")
        return result.reindex(columns=requested).sort_index()


__all__ = ["ExcelCSVProvider"]
