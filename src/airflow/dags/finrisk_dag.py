"""DAG Apache Airflow pour l'orchestration quotidienne de FinRisk Analytics (BC03)."""

from datetime import datetime, timedelta

from airflow.operators.python import PythonOperator

from airflow import DAG
from src.etl.pipeline import run_etl_pipeline
from src.models.fraud_model import train_fraud_model
from src.models.risk_portfolio import compute_portfolio_risk_and_weights

DEFAULT_ARGS = {
    "owner": "finrisk-data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="finrisk_daily_risk_and_fraud_pipeline",
    default_args=DEFAULT_ARGS,
    description="Collecte financière, ETL hybride RGPD, scoring fraude et optimisation portefeuille",
    schedule_interval="0 6 * * 1-5",  # Jours ouvrés à 06h00 UTC
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["rncp38919", "finance", "etl", "ia"],
) as dag:
    t_etl = PythonOperator(
        task_id="extract_transform_load_hybrid",
        python_callable=run_etl_pipeline,
    )

    t_fraud = PythonOperator(
        task_id="train_and_score_fraud_model",
        python_callable=train_fraud_model,
    )

    t_risk = PythonOperator(
        task_id="compute_portfolio_risk_markowitz",
        python_callable=compute_portfolio_risk_and_weights,
    )

    t_etl >> [t_fraud, t_risk]
