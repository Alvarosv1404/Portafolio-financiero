from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from quant_engine.ingestion import DataProvider, ExcelCSVProvider
from quant_engine.ingestion.dt_yfinance import cargar_universo, cierre_sect_yf

DATA_DIR = Path(__file__).parent / "data"


def test_data_provider_is_abstract():
    with pytest.raises(TypeError):
        DataProvider()


def test_cargar_universo(tmp_path):
    path = tmp_path / "universo.xlsx"
    pd.DataFrame(
        {
            "Ticket": ["AAPL", "MSFT"],
            "Nombre": ["Apple", "Microsoft"],
            "Sector": ["Information Technology", "Information Technology"],
        }
    ).to_excel(path, index=False)

    universo = cargar_universo(path)

    assert list(universo.columns) == ["Ticket", "Nombre", "Sector"]
    assert len(universo) == 2
    assert universo["Ticket"].tolist() == ["AAPL", "MSFT"]


def test_cierre_sect_yf_filtra_por_sector(monkeypatch):
    universo = pd.DataFrame(
        {
            "Ticket": ["AAA", "BBB", "CCC"],
            "Sector": ["Financials", "Financials", "Energy"],
        }
    )
    capturado = {}

    def fake_download(tickers, start, end):
        capturado["tickers"] = tickers
        return pd.DataFrame({"Close": [1.0], "Open": [1.0]})

    monkeypatch.setattr("quant_engine.ingestion.dt_yfinance.yf.download", fake_download)

    resultado = cierre_sect_yf(universo, "Financials", "2024-01-01", "2024-02-01")

    assert capturado["tickers"] == ["AAA", "BBB"]
    assert list(resultado.columns) == ["Close", "Open"]


def test_excel_csv_provider_reads_closes_from_example_csv():
    """Lee la plantilla de datos manuales y filtra por ticker y fecha."""
    provider = ExcelCSVProvider(DATA_DIR / "manual_prices.csv")

    prices = provider.llamar_precios(
        ["alicorc1"], start="2025-01-03", end="2025-01-03"
    )

    assert prices.index.tolist() == [pd.Timestamp("2025-01-03")]
    assert list(prices.columns) == ["ALICORC1"]
    assert prices.iloc[0, 0] == pytest.approx(6.90)


def test_excel_csv_provider_reads_wide_excel_file(tmp_path):
    """Lee cierres desde un Excel ancho con una columna por ticker."""
    path = tmp_path / "cierres.xlsx"
    pd.DataFrame(
        {
            "Fecha": ["2025-02-03", "2025-02-04"],
            "AAA": [10.0, 10.5],
            "BBB": [20.0, 19.5],
        }
    ).to_excel(path, index=False)
    provider = ExcelCSVProvider(path)

    prices = provider.llamar_precios(["BBB", "AAA"], "2025-02-03", "2025-02-04")

    assert list(prices.columns) == ["BBB", "AAA"]
    assert prices.loc[pd.Timestamp("2025-02-04"), "BBB"] == pytest.approx(19.5)


@pytest.mark.parametrize(
    ("records", "error"),
    [
        ([{"date": "invalid", "ticker": "AAA", "close": 10}], "fechas contiene valores inválidos"),
        ([{"date": "2025-01-02", "ticker": "AAA", "close": 0}], "mayores que cero"),
        (
            [
                {"date": "2025-01-02", "ticker": "AAA", "close": 10},
                {"date": "2025-01-02", "ticker": "AAA", "close": 11},
            ],
            "duplicadas",
        ),
    ],
)
def test_excel_csv_provider_rejects_invalid_data(tmp_path, records, error):
    """Rechaza fechas, cierres y claves fecha/ticker inválidas."""
    path = tmp_path / "bad.csv"
    pd.DataFrame(records).to_csv(path, index=False)

    with pytest.raises(ValueError, match=error):
        ExcelCSVProvider(path).llamar_precios(["AAA"], "2025-01-01", "2025-01-31")
