"""API REST FastAPI pour l'exposition des modèles IA et du pipeline FinRisk Analytics."""

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from src.config import settings
from src.etl.pipeline import run_etl_pipeline
from src.etl.storage import HybridStorage
from src.models.fraud_model import predict_single_transaction, train_fraud_model
from src.models.risk_portfolio import compute_portfolio_risk_and_weights

app = FastAPI(
    title="FinRisk Analytics API",
    description="API de détection de fraude, gestion des risques financiers et orchestration ETL (RNCP38919BC03).",
    version="1.0.0",
)


def verify_api_key(x_api_key: str = Header(..., description="Clé d'authentification API")) -> str:
    """Vérifie la clé d'API pour sécuriser les endpoints sensibles (LCEN / RGPD)."""
    if x_api_key != settings.api_secret_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API invalide ou manquante.",
        )
    return x_api_key


class TransactionInput(BaseModel):
    tx_type: str = Field(..., examples=["CARD_PAYMENT"])
    merchant_category: str = Field(..., examples=["crypto_exchange"])
    amount: float = Field(..., gt=0, examples=[1450.0])
    is_international: bool = Field(default=False, examples=[True])
    velocity_1h: int = Field(default=1, ge=1, examples=[4])


class FraudPredictionOutput(BaseModel):
    fraud_probability: float
    is_fraud: bool
    risk_level: str


@app.get("/health", tags=["Monitoring"])
def health_check() -> dict:
    """Vérifie l'état de l'API et le mode de stockage actif."""
    storage = HybridStorage()
    try:
        return {"status": "ok", "storage_mode": storage.mode}
    finally:
        storage.close()


@app.post("/predict/fraud", response_model=FraudPredictionOutput, tags=["IA - Fraude"])
def predict_fraud(tx: TransactionInput, _: str = Depends(verify_api_key)) -> dict:
    """Évalue la probabilité de fraude d'une transaction en temps réel."""
    return predict_single_transaction(tx.model_dump())


@app.get("/risk/portfolio", tags=["IA - Risque & Portefeuille"])
def get_portfolio_risk() -> dict:
    """Calcule et retourne les indicateurs de risque (VaR, Sharpe, volatilité) et poids Markowitz."""
    return compute_portfolio_risk_and_weights()


@app.get("/alerts/fraud", tags=["IA - Fraude"])
def get_recent_fraud_alerts(limit: int = 20, _: str = Depends(verify_api_key)) -> dict:
    """Retourne les dernières alertes de fraude journalisées en base NoSQL."""
    storage = HybridStorage()
    try:
        alerts = storage.read_nosql_documents("fraud_alerts", limit=limit)
        return {"count": len(alerts), "alerts": alerts}
    finally:
        storage.close()


@app.post("/pipeline/run", tags=["Orchestration"])
def trigger_full_pipeline(_: str = Depends(verify_api_key)) -> dict:
    """Déclenche manuellement le pipeline complet : ETL -> Modèle Fraude -> Risque Portefeuille."""
    etl_res = run_etl_pipeline()
    fraud_res = train_fraud_model()
    risk_res = compute_portfolio_risk_and_weights()
    return {
        "etl": etl_res,
        "fraud_model": fraud_res,
        "portfolio_risk": {
            "sharpe": risk_res["portfolio_sharpe_ratio"],
            "var_95_daily": risk_res["portfolio_var_95_daily"],
            "volatility": risk_res["portfolio_annualized_volatility"],
        },
    }
