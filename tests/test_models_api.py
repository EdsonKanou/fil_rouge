"""Tests unitaires et fonctionnels pour les modèles IA et l'API FastAPI (Phase 3)."""

from pathlib import Path

from fastapi.testclient import TestClient

from src.api.main import app
from src.config import settings
from src.etl.pipeline import run_etl_pipeline
from src.models.fraud_model import predict_single_transaction, train_fraud_model
from src.models.risk_portfolio import compute_portfolio_risk_and_weights

client = TestClient(app)


def test_fraud_model_training_and_prediction(tmp_path: Path):
    run_etl_pipeline(force_local=True, report_path=tmp_path / "q.md")
    model_file = tmp_path / "fraud.joblib"
    metrics = train_fraud_model(force_local=True, model_path=model_file)

    assert model_file.exists()
    assert metrics["roc_auc"] > 0.65

    pred = predict_single_transaction(
        {
            "tx_type": "TRANSFER",
            "merchant_category": "crypto_exchange",
            "amount": 2500.0,
            "is_international": True,
            "velocity_1h": 5,
        },
        model_path=model_file,
    )
    assert 0.0 <= pred["fraud_probability"] <= 1.0
    assert pred["risk_level"] in {"LOW", "MEDIUM", "HIGH"}


def test_portfolio_risk_weights_sum_to_one():
    summary = compute_portfolio_risk_and_weights(force_local=True)
    weights = [a["recommended_weight"] for a in summary["assets"]]
    assert len(weights) >= 2
    assert abs(sum(weights) - 1.0) < 1e-4
    assert summary["portfolio_var_95_daily"] < 0


def test_api_endpoints_and_auth():
    resp_health = client.get("/health")
    assert resp_health.status_code == 200
    assert resp_health.json()["status"] == "ok"

    # Sans clé API -> 422 (header manquant) ou 401 (clé invalide)
    resp_unauth = client.post(
        "/predict/fraud",
        headers={"X-API-Key": "wrong_key"},
        json={
            "tx_type": "CARD_PAYMENT",
            "merchant_category": "retail",
            "amount": 45.0,
            "is_international": False,
            "velocity_1h": 1,
        },
    )
    assert resp_unauth.status_code == 401

    resp_ok = client.post(
        "/predict/fraud",
        headers={"X-API-Key": settings.api_secret_key},
        json={
            "tx_type": "CARD_PAYMENT",
            "merchant_category": "crypto_exchange",
            "amount": 1800.0,
            "is_international": True,
            "velocity_1h": 5,
        },
    )
    assert resp_ok.status_code == 200
    body = resp_ok.json()
    assert "fraud_probability" in body
    assert "risk_level" in body

    resp_risk = client.get("/risk/portfolio")
    assert resp_risk.status_code == 200
    assert "portfolio_sharpe_ratio" in resp_risk.json()
