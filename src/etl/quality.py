"""Contrôle qualité des données (Pandera), pseudonymisation RGPD et rapport qualité."""

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from pandera.pandas import Check, Column, DataFrameSchema

MARKET_SCHEMA = DataFrameSchema(
    {
        "symbol": Column(str, Check.str_length(min_value=1, max_value=32), nullable=False),
        "open_price": Column(float, Check.gt(0), nullable=False, coerce=True),
        "high_price": Column(float, Check.gt(0), nullable=False, coerce=True),
        "low_price": Column(float, Check.gt(0), nullable=False, coerce=True),
        "close_price": Column(float, Check.gt(0), nullable=False, coerce=True),
        "volume": Column("int64", Check.ge(0), nullable=False, coerce=True),
    },
    strict=False,
)

FX_SCHEMA = DataFrameSchema(
    {
        "base_currency": Column(str, Check.str_length(3, 8), nullable=False),
        "quote_currency": Column(str, Check.str_length(3, 8), nullable=False),
        "rate_value": Column(float, Check.gt(0), nullable=False, coerce=True),
    },
    strict=False,
)

TRANSACTION_SCHEMA = DataFrameSchema(
    {
        "transaction_id": Column(str, nullable=False),
        "customer_pseudo_id": Column(str, Check.str_length(64, 64), nullable=False),
        "tx_type": Column(str, nullable=False),
        "amount": Column(float, Check.gt(0), nullable=False, coerce=True),
        "currency": Column(str, Check.str_length(3, 8), nullable=False),
        "velocity_1h": Column("int64", Check.ge(1), nullable=False, coerce=True),
    },
    strict=False,
)


def pseudonymize_identifier(raw_id: str, salt: str) -> str:
    """Pseudonymise un identifiant client via SHA-256 salé (conformité RGPD)."""
    payload = f"{salt}:{raw_id}".encode()
    return hashlib.sha256(payload).hexdigest()


def validate_and_measure(
    df: pd.DataFrame,
    schema: DataFrameSchema,
    dataset_name: str,
    key_cols: list[str],
) -> tuple[pd.DataFrame, dict]:
    """Nettoie les doublons, valide le schéma Pandera et calcule les métriques qualité."""
    raw_count = len(df)
    null_count = int(df.isna().sum().sum())
    dup_count = int(df.duplicated(subset=key_cols).sum()) if key_cols else 0

    cleaned = df.dropna().drop_duplicates(subset=key_cols, keep="last").copy()
    validated = schema.validate(cleaned)

    metrics = {
        "dataset": dataset_name,
        "raw_rows": raw_count,
        "valid_rows": len(validated),
        "null_cells_detected": null_count,
        "duplicates_removed": dup_count,
        "completeness_pct": round(100.0 * len(validated) / raw_count, 2) if raw_count else 0.0,
        "schema_status": "PASSED",
        "checked_at": datetime.now(UTC).isoformat(),
    }
    return validated, metrics


def generate_quality_report_md(metrics_list: list[dict], output_path: Path, storage_backend: str) -> Path:
    """Génère le livrable Markdown du rapport sur la qualité des données (BC02)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    now_str = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")

    rows_md = "\n".join(
        f"| `{m['dataset']}` | {m['raw_rows']} | {m['valid_rows']} | "
        f"{m['null_cells_detected']} | {m['duplicates_removed']} | "
        f"{m['completeness_pct']} % | **{m['schema_status']}** |"
        for m in metrics_list
    )

    content = f"""# Phase 2 (`RNCP38919BC02`) — Rapport sur la qualité des données collectées

**Projet** : FinRisk Analytics — Gestion des Risques Financiers  
**Date d'exécution ETL** : {now_str}  
**Backend de stockage actif** : `{storage_backend}`

---

## 1. Synthèse des contrôles qualité (Pandera)

| Jeu de données | Lignes brutes | Lignes valides | Cellules nulles | Doublons supprimés | Complétude | Statut schéma |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
{rows_md}

---

## 2. Règles d'intégrité et sécurité appliquées

1. **Contrats de schéma (`pandera`)** :
   * `market_prices` : prix OHLC strictement positifs (`> 0`), volume `>= 0`, unicité sur `(symbol, trade_date)`.
   * `fx_rates` : taux de change strictement positifs (`> 0`), unicité sur `(base_currency, quote_currency, rate_date)`.
   * `transactions` : montants strictement positifs (`> 0`), vélocité `>= 1`, unicité sur `transaction_id`.
2. **Conformité RGPD (*Privacy by Design*)** :
   * Le champ nominatif `customer_id` est systématiquement transformé en `customer_pseudo_id` via hachage `SHA-256` salé (64 caractères hexadécimaux) avant toute écriture en base SQL.
   * La colonne source `customer_id` est supprimée du flux analytique.
3. **Traçabilité NoSQL** :
   * Chaque exécution ETL enregistre les métadonnées d'extraction et ce rapport qualité dans la collection `etl_logs` (MongoDB / Data Lake JSONL).
"""
    output_path.write_text(content, encoding="utf-8")
    return output_path
