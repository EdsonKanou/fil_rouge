"""Modèle de détection de fraude transactionnelle (scikit-learn)."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import settings
from src.etl.storage import HybridStorage

NUMERIC_FEATURES = ["amount", "velocity_1h", "is_international_num"]
CATEGORICAL_FEATURES = ["tx_type", "merchant_category"]
DEFAULT_MODEL_PATH = settings.models_dir / "fraud_model.joblib"


def _prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """Prépare les variables explicatives à partir du DataFrame de transactions."""
    out = df.copy()
    out.columns = [str(c) for c in out.columns]
    out["is_international_num"] = out["is_international"].astype(int)
    return out[NUMERIC_FEATURES + CATEGORICAL_FEATURES]


def train_fraud_model(
    force_local: bool = False,
    model_path: Path | None = None,
) -> dict[str, Any]:
    """Entraîne le modèle RandomForest de détection de fraude et sauvegarde l'artefact."""
    storage = HybridStorage(force_local=force_local)
    try:
        df = storage.read_table("transactions")
        if df.empty or "is_fraud_label" not in df.columns:
            raise ValueError("Table `transactions` vide ou sans colonne `is_fraud_label`.")

        X = _prepare_features(df)
        y = df["is_fraud_label"].astype(int)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42, stratify=y
        )

        preprocessor = ColumnTransformer(
            transformers=[
                ("num", StandardScaler(), NUMERIC_FEATURES),
                ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
            ]
        )

        pipeline = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=120,
                        max_depth=6,
                        min_samples_leaf=5,
                        class_weight="balanced",
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        )

        pipeline.fit(X_train, y_train)
        y_proba = pipeline.predict_proba(X_test)[:, 1]
        y_pred = (y_proba >= 0.5).astype(int)

        auc = float(roc_auc_score(y_test, y_proba))
        report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)

        target_path = model_path or DEFAULT_MODEL_PATH
        target_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipeline, target_path)

        # Scoring global sur les transactions stockées et journalisation des alertes en NoSQL
        all_proba = pipeline.predict_proba(X)[:, 1]
        df["fraud_score"] = all_proba.round(4)
        df["is_fraud_predicted"] = (all_proba >= 0.5).astype(int)
        storage.save_dataframe(df, "transactions", if_exists="replace")

        alerts = df[df["is_fraud_predicted"] == 1][
            ["transaction_id", "customer_pseudo_id", "amount", "tx_type", "merchant_category", "fraud_score"]
        ].head(50)
        if not alerts.empty:
            storage.insert_nosql_documents("fraud_alerts", alerts.to_dict(orient="records"))

        metrics = {
            "model_name": "RandomForestFraudDetector",
            "roc_auc": round(auc, 4),
            "fraud_precision": round(float(report.get("1", {}).get("precision", 0.0)), 4),
            "fraud_recall": round(float(report.get("1", {}).get("recall", 0.0)), 4),
            "fraud_f1": round(float(report.get("1", {}).get("f1-score", 0.0)), 4),
            "alerts_flagged": int((all_proba >= 0.5).sum()),
            "model_path": str(target_path),
            "trained_at": datetime.now(UTC).isoformat(),
        }
        storage.insert_nosql_documents("model_registry", [metrics])
        return metrics
    finally:
        storage.close()


def predict_single_transaction(payload: dict[str, Any], model_path: Path | None = None) -> dict[str, Any]:
    """Prédit la probabilité de fraude d'une transaction unitaire."""
    target_path = model_path or DEFAULT_MODEL_PATH
    if not target_path.exists():
        train_fraud_model(force_local=True, model_path=target_path)

    pipeline: Pipeline = joblib.load(target_path)
    df_input = pd.DataFrame([payload])
    X_input = _prepare_features(df_input)
    proba = float(pipeline.predict_proba(X_input)[:, 1][0])
    is_fraud = proba >= 0.5
    risk_level = "HIGH" if proba >= 0.75 else ("MEDIUM" if proba >= 0.40 else "LOW")

    return {
        "fraud_probability": round(proba, 4),
        "is_fraud": bool(is_fraud),
        "risk_level": risk_level,
    }
