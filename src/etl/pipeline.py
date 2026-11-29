"""Pipeline ETL principal : Extraction -> Qualité & RGPD -> Chargement Hybride."""

import logging
from pathlib import Path

from src.config import settings
from src.etl.quality import (
    FX_SCHEMA,
    MARKET_SCHEMA,
    TRANSACTION_SCHEMA,
    generate_quality_report_md,
    pseudonymize_identifier,
    validate_and_measure,
)
from src.etl.storage import HybridStorage
from src.extract.market_extractor import fetch_ecb_fx_rates, fetch_stooq_prices
from src.extract.transaction_extractor import load_or_generate_transactions

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def run_etl_pipeline(force_local: bool = False, report_path: Path | None = None) -> dict:
    """Exécute le pipeline ETL complet et retourne un résumé des métriques."""
    storage = HybridStorage(force_local=force_local)
    try:
        # 1. Extraction
        df_market_raw, market_logs = fetch_stooq_prices()
        df_fx_raw, fx_logs = fetch_ecb_fx_rates()
        df_tx_raw, tx_meta = load_or_generate_transactions()

        # 2. Transformation & Pseudonymisation RGPD
        df_tx_transformed = df_tx_raw.copy()
        df_tx_transformed["customer_pseudo_id"] = df_tx_transformed["customer_id"].astype(str).apply(
            lambda cid: pseudonymize_identifier(cid, settings.rgpd_hash_salt)
        )
        df_tx_transformed = df_tx_transformed.drop(columns=["customer_id"])

        # 3. Validation qualité (Pandera)
        df_market, m_market = validate_and_measure(df_market_raw, MARKET_SCHEMA, "market_prices", ["symbol", "trade_date"])
        df_fx, m_fx = validate_and_measure(df_fx_raw, FX_SCHEMA, "fx_rates", ["base_currency", "quote_currency", "rate_date"])
        df_tx, m_tx = validate_and_measure(df_tx_transformed, TRANSACTION_SCHEMA, "transactions", ["transaction_id"])

        # 4. Chargement Hybride (SQL + NoSQL)
        storage.save_dataframe(df_market, "market_prices", if_exists="replace")
        storage.save_dataframe(df_fx, "fx_rates", if_exists="replace")
        storage.save_dataframe(df_tx, "transactions", if_exists="replace")

        metrics_list = [m_market, m_fx, m_tx]
        storage.insert_nosql_documents("extraction_logs", market_logs + fx_logs + [tx_meta])
        storage.insert_nosql_documents("etl_quality_reports", metrics_list)

        # 5. Génération du livrable Rapport Qualité
        target_report = report_path or (settings.docs_dir / "04_rapport_qualite_donnees.md")
        generate_quality_report_md(metrics_list, target_report, storage.mode)

        summary = {
            "storage_mode": storage.mode,
            "market_rows": len(df_market),
            "fx_rows": len(df_fx),
            "transaction_rows": len(df_tx),
            "report_path": str(target_report),
        }
        logger.info("ETL terminé avec succès : %s", summary)
        return summary
    finally:
        storage.close()


if __name__ == "__main__":
    run_etl_pipeline()
