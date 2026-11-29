"""Extraction des données de marché (Stooq) et taux de change (ECB Data Portal)."""

import logging
from datetime import UTC, datetime
from io import StringIO

import numpy as np
import pandas as pd
import requests

logger = logging.getLogger(__name__)

DEFAULT_STOOQ_SYMBOLS = ["spy.us", "qqq.us", "aapl.us", "msft.us", "eurusd"]
DEFAULT_ECB_CURRENCIES = ["USD", "GBP", "CHF", "JPY"]


def _generate_fallback_market_data(symbol: str, days: int = 120) -> pd.DataFrame:
    """Génère des séries OHLCV réalistes si Stooq est inaccessible hors-ligne."""
    rng = np.random.default_rng(abs(hash(symbol)) % (2**32))
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    base_price = 100.0 + (abs(hash(symbol)) % 200)
    returns = rng.normal(0.0004, 0.014, size=days)
    close = base_price * np.exp(np.cumsum(returns))
    high = close * (1 + rng.uniform(0.001, 0.015, size=days))
    low = close * (1 - rng.uniform(0.001, 0.015, size=days))
    open_p = close * (1 + rng.normal(0.0, 0.005, size=days))
    volume = rng.integers(100_000, 5_000_000, size=days)

    return pd.DataFrame(
        {
            "symbol": symbol.upper(),
            "trade_date": dates.date,
            "open_price": np.round(open_p, 4),
            "high_price": np.round(high, 4),
            "low_price": np.round(low, 4),
            "close_price": np.round(close, 4),
            "volume": volume,
            "source": "stooq_fallback",
        }
    )


def fetch_stooq_prices(
    symbols: list[str] | None = None,
    days_limit: int = 180,
    timeout: int = 10,
) -> tuple[pd.DataFrame, list[dict]]:
    """Extrait les cours historiques depuis Stooq (CSV) et conserve les logs bruts."""
    target_symbols = symbols or DEFAULT_STOOQ_SYMBOLS
    frames: list[pd.DataFrame] = []
    raw_logs: list[dict] = []

    for sym in target_symbols:
        url = f"https://stooq.com/q/d/l/?s={sym.lower()}&i=d"
        now_iso = datetime.now(UTC).isoformat()
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            df = pd.read_csv(StringIO(resp.text))
            if df.empty or "Date" not in df.columns or "Close" not in df.columns:
                raise ValueError(f"Format CSV Stooq inattendu pour {sym}")

            df = df.tail(days_limit).copy()
            df_norm = pd.DataFrame(
                {
                    "symbol": sym.upper(),
                    "trade_date": pd.to_datetime(df["Date"]).dt.date,
                    "open_price": pd.to_numeric(df["Open"], errors="coerce"),
                    "high_price": pd.to_numeric(df["High"], errors="coerce"),
                    "low_price": pd.to_numeric(df["Low"], errors="coerce"),
                    "close_price": pd.to_numeric(df["Close"], errors="coerce"),
                    "volume": pd.to_numeric(df.get("Volume", 0), errors="coerce").fillna(0).astype("int64"),
                    "source": "stooq",
                }
            )
            frames.append(df_norm)
            raw_logs.append(
                {
                    "source": "stooq",
                    "symbol": sym.upper(),
                    "status": "ok",
                    "rows": len(df_norm),
                    "fetched_at": now_iso,
                }
            )
        except (requests.RequestException, ValueError, KeyError) as exc:
            logger.warning("Stooq indisponible pour %s (%s) -> fallback utilisé.", sym, exc)
            df_fb = _generate_fallback_market_data(sym, days=days_limit)
            frames.append(df_fb)
            raw_logs.append(
                {
                    "source": "stooq_fallback",
                    "symbol": sym.upper(),
                    "status": "fallback",
                    "error": str(exc),
                    "rows": len(df_fb),
                    "fetched_at": now_iso,
                }
            )

    combined = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return combined, raw_logs


def _generate_fallback_fx_rates(currency: str, days: int = 60) -> pd.DataFrame:
    """Génère des taux de change EUR/{currency} si l'API ECB est inaccessible."""
    base_rates = {"USD": 1.08, "GBP": 0.85, "CHF": 0.96, "JPY": 162.0}
    rng = np.random.default_rng(abs(hash(currency)) % (2**32))
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    start = base_rates.get(currency, 1.0)
    values = start * np.exp(np.cumsum(rng.normal(0.0, 0.004, size=days)))
    return pd.DataFrame(
        {
            "base_currency": "EUR",
            "quote_currency": currency.upper(),
            "rate_date": dates.date,
            "rate_value": np.round(values, 6),
            "source": "ecb_fallback",
        }
    )


def fetch_ecb_fx_rates(
    currencies: list[str] | None = None,
    last_n: int = 60,
    timeout: int = 10,
) -> tuple[pd.DataFrame, list[dict]]:
    """Extrait les taux de change quotidiens depuis l'API ECB Data Portal (séries EXR)."""
    target_currencies = currencies or DEFAULT_ECB_CURRENCIES
    frames: list[pd.DataFrame] = []
    raw_logs: list[dict] = []

    for curr in target_currencies:
        url = (
            f"https://data-api.ecb.europa.eu/service/data/EXR/"
            f"D.{curr.upper()}.EUR.SP00.A?lastNObservations={last_n}&format=csvdata"
        )
        now_iso = datetime.now(UTC).isoformat()
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            df = pd.read_csv(StringIO(resp.text))
            if df.empty or "TIME_PERIOD" not in df.columns or "OBS_VALUE" not in df.columns:
                raise ValueError(f"Format CSV ECB inattendu pour {curr}")

            df_norm = pd.DataFrame(
                {
                    "base_currency": "EUR",
                    "quote_currency": curr.upper(),
                    "rate_date": pd.to_datetime(df["TIME_PERIOD"]).dt.date,
                    "rate_value": pd.to_numeric(df["OBS_VALUE"], errors="coerce"),
                    "source": "ecb_api",
                }
            )
            frames.append(df_norm)
            raw_logs.append(
                {
                    "source": "ecb_api",
                    "currency": curr.upper(),
                    "status": "ok",
                    "rows": len(df_norm),
                    "fetched_at": now_iso,
                }
            )
        except (requests.RequestException, ValueError, KeyError) as exc:
            logger.warning("ECB API indisponible pour %s (%s) -> fallback utilisé.", curr, exc)
            df_fb = _generate_fallback_fx_rates(curr, days=last_n)
            frames.append(df_fb)
            raw_logs.append(
                {
                    "source": "ecb_fallback",
                    "currency": curr.upper(),
                    "status": "fallback",
                    "error": str(exc),
                    "rows": len(df_fb),
                    "fetched_at": now_iso,
                }
            )

    combined = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return combined, raw_logs
