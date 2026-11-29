"""Tests unitaires et fonctionnels pour le pipeline ETL et le stockage hybride (Phase 2)."""

from pathlib import Path

from src.etl.pipeline import run_etl_pipeline
from src.etl.quality import pseudonymize_identifier
from src.etl.storage import HybridStorage
from src.extract.transaction_extractor import load_or_generate_transactions


def test_pseudonymization_is_deterministic_and_irreversible():
    p1 = pseudonymize_identifier("CUST-12345", "salt_test")
    p2 = pseudonymize_identifier("CUST-12345", "salt_test")
    p3 = pseudonymize_identifier("CUST-99999", "salt_test")
    assert p1 == p2
    assert p1 != p3
    assert len(p1) == 64
    assert "12345" not in p1


def test_transaction_generator_produces_valid_dataset():
    df, meta = load_or_generate_transactions(n_rows=200, seed=7)
    assert len(df) == 200
    assert "customer_id" in df.columns
    assert df["amount"].gt(0).all()
    assert meta["rows"] == 200


def test_etl_pipeline_local_end_to_end(tmp_path: Path):
    report = tmp_path / "quality_report.md"
    summary = run_etl_pipeline(force_local=True, report_path=report)

    assert summary["market_rows"] > 0
    assert summary["fx_rows"] > 0
    assert summary["transaction_rows"] == 2500
    assert report.exists()

    storage = HybridStorage(force_local=True)
    try:
        df_tx = storage.read_table("transactions")
        assert "customer_id" not in df_tx.columns
        assert "customer_pseudo_id" in df_tx.columns
        logs = storage.read_nosql_documents("etl_quality_reports", limit=5)
        assert len(logs) >= 3
    finally:
        storage.close()
