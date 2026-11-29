# Portafolio financiero · Motor cuantitativo

![Tests](https://github.com/Alvarosv1404/Portafolio-financiero/actions/workflows/tests.yml/badge.svg)

Motor cuantitativo de portafolios con API FastAPI en Python y dashboard React + TypeScript.
Integra datos públicos, auditoría de calidad, optimización Markowitz, métricas de riesgo,
proyecciones bootstrap y backtests walk-forward reproducibles.

<!-- Guarda una captura actualizada del dashboard en docs/img/dashboard.png. -->
![Captura del dashboard](docs/img/dashboard.png)

## Estado actual

- [x] Estructura base del paquete `quant_engine`.
- [x] Configuración central con `.env` y `.env.example`.
- [x] Lectura del universo de activos desde Excel.
- [x] Descarga histórica con yfinance.
- [x] Notebooks de exploración (sin credenciales hardcodeadas).
- [x] Capa de datos con yfinance, limpieza y caché en disco.
- [x] Auditoría de calidad (gaps, outliers, cobertura, movimientos extremos).
- [x] Markowitz: máximo Sharpe y frontera eficiente con restricciones.
- [x] ARIMA sobre el portafolio con validación fuera de muestra.
- [x] ARIMA por activo con ADF/KPSS, Ljung-Box, Jarque-Bera, ARCH-LM, raíces y MAPE.
- [x] 5 carteras sobre la misma frontera (bajo riesgo, moderado, ideal, riesgoso y total).
- [x] Top 10 por score compuesto y reoptimización de la cartera.
- [x] Simulador de inversión con acciones enteras y efectivo residual.
- [x] GARCH(1,1) para la cartera y para cada activo del Top 10.
- [x] Señales de compra/venta combinando μ/σ, momentum y ARIMA.
- [x] API FastAPI y dashboard web conectado.
- [x] Dashboard accesible por Tailscale.
- [x] VaR histórico/paramétrico, CVaR, Sortino y Calmar del portafolio.
- [x] Backtest walk-forward contra SPY y pesos iguales, con costos de transacción.
- [x] Escenarios Monte Carlo por bootstrap de retornos históricos.
- [ ] Usar la composición histórica del S&P 500 para eliminar el sesgo de supervivencia.
- [ ] Comparación automática entre proveedores alternativos.
- [x] Proveedor Excel/CSV para precios manuales por fecha y ticker.
- [ ] Autenticación si se expone fuera de la red privada.
- [x] CI con pytest para cada push y pull request.

## Requisitos

- Python 3.11 o superior.
- Node.js 20 o superior (para el dashboard web).
- Git.
- Windows, macOS o Linux.

## Instalación

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev,providers,api]"
```

En Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev,providers,api]"
```

## Configuración de credenciales

1. Copia la plantilla:

```powershell
Copy-Item config/.env.example config/.env
```

2. Completa las claves en `config/.env`.
3. Nunca subas `config/.env` a GitHub. Ya está en `.gitignore`.

Uso desde Python:

```python
from quant_engine.config import get_settings

settings = get_settings()
token = settings.require("finnhub_api_key")
```

Variables disponibles:

| Variable | Uso |
|---|---|
| `ALPHA_VANTAGE_API_KEY` | Pruebas puntuales (plan gratuito muy limitado) |
| `TWELVE_DATA_API_KEY` | Proveedor secundario / fallback |
| `FINNHUB_API_KEY` | Cotizaciones en tiempo real y websocket (EE. UU.) |
| `MARKETSTACK_API_KEY` | Datos EOD secundarios |
| `TIINGO_API_KEY` | Validación de datos EOD |
| `IPSTACK_API_KEY` | Geolocalización de IPs (no es dato de mercado) |
| `DEFAULT_DATA_PROVIDER` | `yfinance`, `finnhub`, `twelvedata`, etc. |
| `DATA_CACHE_DIR` | Carpeta de caché local |
| `REQUEST_TIMEOUT` | Timeout HTTP en segundos |

## Estructura

```mermaid
flowchart LR
    A[yfinance / Excel-CSV] --> B[Ingestion DataProvider]
    B --> C[Auditoría y limpieza]
    C --> D[Analytics: Markowitz, riesgo, escenarios]
    D --> E[Backtest walk-forward]
    D --> F[API FastAPI]
    E --> F
    F --> G[Dashboard React + TypeScript]
```

```text
.
├── config/
│   ├── .env.example          # plantilla versionada
│   └── SP500_yfinance.xlsx   # universo de activos
├── notebooks/
│   ├── Pruebas_de_importacion.ipynb
│   ├── portafolio.ipynb
│   └── Ideal portafolio.ipynb
├── src/quant_engine/
│   ├── config.py             # configuración tipada
│   ├── universe.py           # universo y metadatos de activos
│   ├── service.py            # descarga, cálculo y payload del dashboard
│   ├── analytics/
│   │   ├── stats.py          # retornos, volatilidad, drawdown
│   │   ├── optimization.py   # máximo Sharpe, mínima varianza y frontera
│   │   ├── portfolio.py      # perfiles, Top 10 e inversión
│   │   ├── backtest.py       # evaluación walk-forward out-of-sample
│   │   ├── scenarios.py      # bootstrap Monte Carlo
│   │   ├── diagnostics.py    # ADF/KPSS, Ljung-Box, Jarque-Bera, ARCH-LM
│   │   ├── volatility.py     # GARCH(1,1) de cartera y activos
│   │   ├── signals.py        # señales de compra/venta
│   │   └── forecast.py       # ARIMA, bandas y proyecciones
│   ├── audit/quality.py      # controles de calidad de datos
│   ├── api/app.py            # API FastAPI
│   └── ingestion/
│       ├── base_provider.py  # contrato DataProvider
│       ├── dt_yfinance.py    # utilidades yfinance
│       └── excel_csv_provider.py # cierres manuales Excel/CSV
├── tests/
├── web/                      # dashboard React + Vite
├── .github/workflows/tests.yml
├── docs/img/                 # captura de pantalla del dashboard
├── pyproject.toml
└── requirements.txt
```

## Uso rápido

```python
import pandas as pd

from quant_engine.ingestion.dt_yfinance import cargar_universo, cierre_sect_yf

universo = cargar_universo("config/SP500_yfinance.xlsx")
finanzas = cierre_sect_yf(universo, "Financials", "2023-02-01", "2023-09-01")
finanzas.head()
```

### Datos manuales desde Excel o CSV

El proveedor acepta tablas largas (`date,ticker,close`) o la plantilla
`date,ticker,field,value` (filtra `field=close`/`cierre`), además de tablas anchas
con una columna por ticker:

```python
from quant_engine.ingestion import ExcelCSVProvider

provider = ExcelCSVProvider("tests/data/manual_prices.csv")
cierres = provider.llamar_precios(["ALICORC1"], "2025-01-02", "2025-01-31")
```

## API del motor

Terminal 1, desde la raíz:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn quant_engine.api.app:app --host 0.0.0.0 --port 8000
```

Endpoints:

| Endpoint | Uso |
|---|---|
| `GET /api/health` | Estado del servicio |
| `GET /api/universe` | Universo por defecto y benchmark |
| `GET /api/dashboard` | Dashboard completo calculado con datos reales |
| `GET /api/backtest` | Perfiles walk-forward frente a SPY y pesos iguales |

Parámetros de `/api/dashboard`:

- `refresh=true`: ignora la caché de 15 minutos.
- `tickers=AAPL,MSFT,...`: universo personalizado.
- `start`, `end`: ventana histórica en ISO.
- `max_weight`: tope por activo (por defecto `0.18`).
- `risk_free`: tasa libre de riesgo anual (por defecto `0.04`).
- `capital`: capital simulado para el KPI de valor (por defecto `100000`).

Si yfinance falla, la API devuelve la última copia guardada en `data/cache/dashboard.json` y marca `meta.stale = true`.

El backtest se solicita bajo demanda y admite `tickers`, `start`, `end`, `window`
(252 días por defecto), `rebalance_months` (1 por defecto), `transaction_cost`
(0.001 por defecto), `max_weight` y `risk_free`. La rotación informa el volumen total
negociado respecto al capital inicial; el costo se aplica al volumen negociado en
cada rebalanceo.

## Dashboard web

Terminal 2:

```powershell
cd web
npm ci
npm run dev
```

Abre `http://localhost:5173` (si el puerto está ocupado, Vite usa el siguiente y lo muestra en consola). Vistas incluidas: Resumen, Datos, Auditoría, ARIMA, Markowitz, Carteras, Backtest, Top 10, Inversión, Señales y GARCH. La web consume `/api/dashboard` a través del proxy de Vite y solicita el backtest al abrir esa vista.

El resumen incluye el abanico Monte Carlo de percentiles 5/50/95 y probabilidad de
pérdida al horizonte anual. La vista Backtest grafica las curvas acumuladas y compara
retorno anualizado, volatilidad, Sharpe, máximo drawdown y rotación.

| Vista | Qué muestra |
|---|---|
| Carteras | Los 5 perfiles con pesos, retorno esperado, volatilidad y Sharpe |
| Top 10 | Score compuesto y la cartera reoptimizada con esos 10 activos |
| Inversión | Acciones enteras comprables, efectivo residual y valor a 1/3/6 meses |
| Señales | Avisos por activo combinando μ/σ, momentum y veredicto ARIMA |
| Backtest | Curvas walk-forward de cinco perfiles, SPY y pesos iguales; tabla comparativa |
| ARIMA | Pronóstico del portafolio y diagnóstico individual por activo |
| GARCH | Volatilidad condicional de la cartera Top 10 y de cada activo |

### Abrir desde otro dispositivo (Tailscale)

Vite escucha en todas las interfaces. Obtén la IP privada:

```powershell
tailscale ip -4
```

Y abre desde tu otro equipo o teléfono:

```text
http://<IP-TAILSCALE>:5173
```

La API no se expone aparte: Vite proxya `/api` hacia `127.0.0.1:8000`. Mantén el acceso dentro de tu tailnet; no publiques el puerto a Internet.

### Qué se calcula de verdad

1. yfinance descarga cierres ajustados de 20 activos + SPY (3 años para el dashboard; 5 para el backtest).
2. Se limpian precios, se calculan retornos logarítmicos y la covarianza anualizada con contracción.
3. Markowitz maximiza el Sharpe (suma 1, sin cortos, tope por activo) y genera la frontera eficiente.
4. Sobre esa misma frontera se construyen 5 perfiles: mínima varianza, volatilidad intermedia, máximo Sharpe, máximo retorno y la unión de los cuatro.
5. El Top 10 combina peso promedio en los perfiles, Sharpe individual y momentum de 6 meses; luego se reoptimiza a máximo Sharpe.
6. La inversión usa acciones enteras: `piso(monto / precio)`, efectivo residual y proyección con el retorno mensual del activo.
7. ARIMA se ajusta por activo: `d` se decide con ADF/KPSS, `p` y `q` por AIC, y se reportan supuestos, veredicto y MAPE fuera de muestra.
8. GARCH(1,1) estima la volatilidad condicional anualizada del activo y de la cartera (retornos `R × w`).
9. Las señales combinan μ/σ a 21 días, momentum y el veredicto ARIMA; son consejos, no órdenes.
10. La auditoría revisa gaps contra el calendario real de SPY, nulos, precios inválidos, outliers y movimientos extremos.
11. El backtest estima pesos con 252 observaciones previas, rebalancea mensualmente por defecto y aplica 0.1% de costo sobre el volumen negociado.
12. Los escenarios Monte Carlo remuestrean con reemplazo los retornos históricos del portafolio (2,000 simulaciones, horizonte de 252 días).

### Resultado de referencia del backtest

Ejecución con yfinance sobre los 20 activos predeterminados —AAPL, MSFT, NVDA, AVGO,
JPM, LLY, UNH, AMZN, TSLA, GOOGL, META, XOM, CVX, CAT, GE, KO, PEP, NEE, LIN y PLD—
más SPY. La lista se define en [`DEFAULT_UNIVERSE`](src/quant_engine/universe.py).
Periodo evaluado del 2022-11-29 al 2026-11-27, ventana de 252 días, rebalanceo
mensual y costo predeterminado de 0.1% por monto negociado. Los resultados se
calculan netos de costos y pueden cambiar al actualizarse los datos del proveedor.

| Estrategia | Retorno anualizado | Volatilidad | Sharpe | Máx. drawdown | Rotación acumulada |
|---|---:|---:|---:|---:|---:|
| Bajo riesgo | 13.39% | 11.10% | 0.85 | -11.89% | 865.34% |
| Moderado | 19.58% | 14.05% | 1.11 | -17.96% | 2,370.98% |
| Ideal | 27.44% | 16.80% | 1.40 | -18.76% | 3,143.00% |
| Riesgoso | 36.22% | 26.13% | 1.23 | -30.29% | 4,153.84% |
| Total | 24.31% | 15.38% | 1.32 | -19.25% | 2,115.27% |
| S&P 500 (SPY) | 16.70% | 15.52% | 0.82 | -18.92% | 100.00% |
| Pesos iguales | 29.50% | 15.39% | 1.66 | -18.04% | 658.64% |

En esta muestra, el perfil ideal superó al SPY, pero no a la cartera de pesos iguales.
Ambos resultados están inflados por sesgo de supervivencia: el universo usa la
composición actual del S&P 500 y excluye empresas que salieron del índice.

#### Sensibilidad a costos de transacción

Comparación sobre los mismos precios y parámetros; solo cambia el costo por monto
negociado en cada rebalanceo. El valor predeterminado del motor permanece en 0.1%.

| Perfil | Retorno 0.1% | Sharpe 0.1% | Retorno 0.3% | Sharpe 0.3% | Retorno 0.5% | Sharpe 0.5% |
|---|---:|---:|---:|---:|---:|---:|
| Bajo riesgo | 13.39% | 0.85 | 12.99% | 0.81 | 12.59% | 0.78 |
| Moderado | 19.58% | 1.11 | 18.61% | 1.04 | 17.65% | 0.97 |
| Ideal | 27.44% | 1.40 | 26.26% | 1.32 | 25.09% | 1.25 |
| Riesgoso | 36.22% | 1.23 | 34.95% | 1.18 | 33.69% | 1.14 |
| Total | 24.31% | 1.32 | 23.50% | 1.27 | 22.68% | 1.22 |

El universo limitado a estos 20 activos, elegidos con información actual, añade
sesgo de selección retrospectiva al sesgo de supervivencia: la selección puede
favorecer empresas que hoy parecen atractivas y omitir las que no fueron elegidas.

### Limitaciones metodológicas

El backtest walk-forward estima los pesos con una ventana histórica anterior a cada
periodo de inversión; aun así, no elimina todos los sesgos de los datos. El universo
de acciones usa la composición actual del S&P 500, no la membresía histórica de cada
fecha. Esto introduce **sesgo de supervivencia**: las empresas que quebraron o salieron
del índice quedan fuera y el rendimiento histórico puede verse sobreestimado.

Para mitigarlo, usa constituyentes históricos punto en el tiempo (incluyendo empresas
deslistadas), precios ajustados por dividendos y eventos corporativos, y rebalancea el
universo solo con la información disponible en cada fecha.

> Resultados con fines educativos y de investigación; no constituyen recomendación de inversión. Rendimientos pasados no garantizan resultados futuros.

## Tests

```powershell
python -m pytest
```

Cubren configuración, ingesta Excel/CSV, estadística, optimización, riesgo, escenarios,
backtest (incluyendo una prueba contra look-ahead), auditoría, ARIMA, API y servicio con
precios sintéticos (sin depender de la red).

## Proveedores de datos

| Proveedor | Rol recomendado | Limitación |
|---|---|---|
| yfinance | Histórico masivo y prototipos | No oficial, datos delayed, sin SLA |
| Finnhub | Tiempo real y websocket | Solo mercado de EE. UU. |
| Twelve Data | Fallback y activos múltiples | Rate limit en plan gratuito |
| Tiingo | Validación EOD | Plan gratuito limitado |
| Alpha Vantage | Pruebas puntuales | 25 requests/día |
| Marketstack | EOD secundario | Plan gratuito muy limitado |
| Excel/CSV | Cierres manuales, útil para Perú | Depende de la fuente y el ajuste de precios |

## Seguridad

- Las credenciales viven en `config/.env`, que está ignorado por git.
- `config/.env.example` solo contiene placeholders.
- **Borrar una rama no elimina los commits del historial de GitHub.** Si una clave estuvo commiteada, debe considerarse comprometida y rotarse en el panel del proveedor.
- Para producción, usa un gestor de secretos (GitHub Actions Secrets, 1Password, Doppler, AWS Secrets Manager, etc.).
- Activa GitHub Secret Scanning y push protection si el repositorio lo permite.

## Aviso

Resultados con fines educativos y de investigación; no constituyen recomendación de inversión. Rendimientos pasados no garantizan resultados futuros.

yfinance es una fuente pública no oficial y no tiene garantía de disponibilidad.
