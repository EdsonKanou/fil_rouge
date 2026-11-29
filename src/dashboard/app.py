"""Tableau de bord de reporting financier & fraude (Streamlit - Phase 4 BC04)."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from src.etl.pipeline import run_etl_pipeline
from src.etl.storage import HybridStorage
from src.models.fraud_model import predict_single_transaction, train_fraud_model
from src.models.risk_portfolio import compute_portfolio_risk_and_weights

st.set_page_config(page_title="FinRisk Analytics — Reporting", layout="wide")
st.title("FinRisk Analytics — Gestion des Risques Financiers & Fraude")
st.caption("Projet Fil Rouge Data Engineer (RNCP38919) — Architecture Hybride SQL/NoSQL & IA")

with st.sidebar:
    st.header("Pilotage Pipeline")
    if st.button("Exécuter ETL + Modèles IA"):
        with st.spinner("Exécution du pipeline en cours..."):
            run_etl_pipeline()
            train_fraud_model()
            compute_portfolio_risk_and_weights()
        st.success("Pipeline exécuté avec succès.")

storage = HybridStorage()
try:
    st.info(f"Backend de stockage actif : **{storage.mode}**")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Risque & Allocation Optimale (Markowitz)")
        try:
            df_risk = storage.read_table("portfolio_risk_metrics")
            st.dataframe(df_risk, use_container_width=True)
            chart_df = df_risk.set_index("asset_symbol")[["recommended_weight"]]
            st.bar_chart(chart_df)
        except (SQLAlchemyError, ValueError, KeyError):
            st.warning("Aucune métrique de portefeuille trouvée. Cliquez sur « Exécuter ETL + Modèles IA ».")

    with col2:
        st.subheader("Dernières Alertes de Fraude (NoSQL)")
        alerts = storage.read_nosql_documents("fraud_alerts", limit=15)
        if alerts:
            st.dataframe(pd.DataFrame(alerts), use_container_width=True)
        else:
            st.warning("Aucune alerte de fraude enregistrée pour le moment.")

    st.divider()
    st.subheader("Simulateur de Scoring Fraude en Temps Réel")
    c1, c2, c3, c4, c5 = st.columns(5)
    tx_type = c1.selectbox("Type", ["CARD_PAYMENT", "TRANSFER", "CASH_OUT", "ONLINE_PURCHASE"])
    category = c2.selectbox(
        "Catégorie",
        ["retail", "travel", "crypto_exchange", "wire_transfer", "online_services", "luxury"],
    )
    amount = c3.number_input("Montant (EUR)", min_value=1.0, value=1450.0, step=50.0)
    is_intl = c4.checkbox("International", value=True)
    velocity = c5.number_input("Vélocité (1h)", min_value=1, max_value=20, value=4)

    if st.button("Évaluer le risque de fraude"):
        res = predict_single_transaction(
            {
                "tx_type": tx_type,
                "merchant_category": category,
                "amount": float(amount),
                "is_international": bool(is_intl),
                "velocity_1h": int(velocity),
            }
        )
        st.metric("Probabilité de fraude", f"{res['fraud_probability'] * 100:.1f} %", res["risk_level"])
finally:
    storage.close()
