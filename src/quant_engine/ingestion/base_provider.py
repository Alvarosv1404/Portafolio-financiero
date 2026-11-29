from abc import ABC, abstractmethod

import pandas as pd


class DataProvider(ABC):
    """Contrato común para proveedores de precios históricos de mercado."""

    @abstractmethod
    def llamar_precios(
        self, tickets: list[str], start: str, end: str
    ) -> pd.DataFrame:
        """Devuelve cierres en una matriz por fecha (índice) y ticker (columna)."""