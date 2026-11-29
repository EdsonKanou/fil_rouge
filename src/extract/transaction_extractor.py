"""Extraction ou génération de flux transactionnels financiers (détection de fraude)."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

MERCHANT_CATEGORIES = ["retail", "travel", "crypto_exchange", "wire_transfer", "online_services", "luxury"]
TX_TYPES = ["CARD_PAYMENT", "TRANSFER", "CASH_OUT", "ONLINE_PURCHASE"]


def load_or_generate_transactions(
    csv_path: Path | None = None,
    n_rows: int = 2500,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict]:
    """Charge un CSV Kaggle (si présent) ou génère un flux synthétique réaliste de transactions.

    Contient un champ nominatif `customer_id` qui sera pseudonymisé par l'ETL (RGPD).
    """
    now = datetime.now(UTC)
    if csv_path and csv_path.exists():
        df = pd.read_csv(csv_path)
        meta = {
            "source": f"csv:{csv_path.name}",
            "rows": len(df),
            "fetched_at": now.isoformat(),
        }
        return df, meta

    rng = np.random.default_rng(seed)
    customer_ids = [f"CUST-{rng.integers(10000, 99999)}" for _ in range(n_rows)]
    tx_types = rng.choice(TX_TYPES, size=n_rows, p=[0.45, 0.25, 0.15, 0.15])
    categories = rng.choice(MERCHANT_CATEGORIES, size=n_rows, p=[0.35, 0.15, 0.10, 0.15, 0.15, 0.10])
    is_international = rng.choice([False, True], size=n_rows, p=[0.82, 0.18])
    velocity_1h = rng.poisson(lam=1.4, size=n_rows) + 1
    amounts = np.round(rng.lognormal(mean=4.2, sigma=1.1, size=n_rows), 2)

    # Injection réaliste de signaux de fraude (~4-5%)
    fraud_logit = (
        -5.5
        + 2.6 * (amounts > 500).astype(float)
        + 2.0 * is_international.astype(float)
        + 1.3 * (velocity_1h >= 3).astype(float)
        + 1.8 * np.isin(categories, ["crypto_exchange", "wire_transfer"]).astype(float)
    )
    fraud_prob = 1.0 / (1.0 + np.exp(-fraud_logit))
    is_fraud = (rng.random(n_rows) < fraud_prob).astype(int)

    # Accentuation légère des montants sur les fraudes confirmées
    amounts = np.where(is_fraud == 1, np.round(amounts * rng.uniform(1.3, 2.5, size=n_rows), 2), amounts)

    base_ts = now - timedelta(days=30)
    timestamps = [base_ts + timedelta(minutes=int(m)) for m in rng.integers(0, 30 * 24 * 60, size=n_rows)]

    df = pd.DataFrame(
        {
            "transaction_id": [f"TX-{seed}-{i:06d}" for i in range(n_rows)],
            "customer_id": customer_ids,
            "tx_timestamp": pd.to_datetime(timestamps),
            "tx_type": tx_types,
            "amount": amounts,
            "currency": "EUR",
            "merchant_category": categories,
            "is_international": is_international,
            "velocity_1h": velocity_1h,
            "is_fraud_label": is_fraud,
        }
    )

    meta = {
        "source": "synthetic_paysim_like",
        "rows": len(df),
        "fraud_rate": round(float(df["is_fraud_label"].mean()), 4),
        "fetched_at": now.isoformat(),
    }
    return df, meta
