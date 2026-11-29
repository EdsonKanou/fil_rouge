# Phase 2 (`RNCP38919BC02`) — Modélisation des données et architecture ETL

**Projet** : FinRisk Analytics — Gestion des Risques Financiers  
**Rôle** : Data Engineer  
**Référentiel** : RNCP38919 — Bloc 2 (`BC02` : Élaborer l'architecture technique de gestion de données)

---

## 1. Architecture de stockage hybride (SQL + NoSQL)

Le système repose sur une séparation claire des responsabilités entre données **structurées analytiques** (SQL) et données **semi-structurées / journaux** (NoSQL) :

| Couche | Technologie cible (Docker) | Mode local autonome | Usage dans le projet |
| :--- | :--- | :--- | :--- |
| **SQL (Analytique & Transactionnel)** | **PostgreSQL 16** | SQLite | Séries de marché (`market_prices`), taux de change (`fx_rates`), transactions pseudonymisées (`transactions`), métriques de risque (`portfolio_risk_metrics`) |
| **NoSQL (Data Lake & Audit)** | **MongoDB 7** | Data Lake JSONL | Logs d'extraction (`extraction_logs`), rapports qualité (`etl_quality_reports`), alertes de fraude (`fraud_alerts`) |

---

## 2. Modélisation des données (MCD / MLD SQL)

```mermaid
erDiagram
    MARKET_PRICES {
        int id PK
        string symbol
        date trade_date
        decimal open_price
        decimal high_price
        decimal low_price
        decimal close_price
        bigint volume
        string source
        timestamp ingested_at
    }
    FX_RATES {
        int id PK
        string base_currency
        string quote_currency
        date rate_date
        decimal rate_value
        string source
        timestamp ingested_at
    }
    TRANSACTIONS {
        string transaction_id PK
        string customer_pseudo_id
        timestamp tx_timestamp
        string tx_type
        decimal amount
        string currency
        string merchant_category
        boolean is_international
        int velocity_1h
        int is_fraud_label
        decimal fraud_score
        int is_fraud_predicted
        timestamp ingested_at
    }
    PORTFOLIO_RISK_METRICS {
        int id PK
        timestamp computed_at
        string asset_symbol
        decimal annualized_return
        decimal annualized_volatility
        decimal var_95
        decimal sharpe_ratio
        decimal recommended_weight
    }
```

### Justification des choix de modélisation
* **Clés d'unicité métier** : `uq_market_symbol_date` sur `(symbol, trade_date)` et `uq_fx_pair_date` sur `(base_currency, quote_currency, rate_date)` empêchent les doublons lors de ré-exécutions ETL.
* **Indexation** : index sur `tx_timestamp` et `customer_pseudo_id` dans `transactions` pour accélérer les requêtes de scoring et d'audit temporel.
* **Sécurité RGPD** : suppression complète du champ `customer_id` en clair ; seul `customer_pseudo_id` (`SHA-256` salé) est persisté en base SQL.

---

## 3. Procédures ETL (`Extract -> Transform -> Load`)

### 3.1 Extract (`src/extract/`)
* `market_extractor.py` :
  * Récupère les cours historiques OHLCV via **Stooq** (`https://stooq.com/q/d/l/?s={symbol}&i=d`) pour un panier d'actifs (`SPY.US`, `QQQ.US`, `AAPL.US`, `MSFT.US`, `EURUSD`).
  * Récupère les taux de change quotidiens **EUR/{USD, GBP, CHF, JPY}** via l'**API ECB Data Portal** (séries `EXR`).
  * Mécanisme de résilience : en cas d'indisponibilité réseau ou de quota, bascule automatique sur un générateur statistique cohérent tout en journalisant l'événement dans MongoDB (`status: "fallback"`).
* `transaction_extractor.py` :
  * Charge un CSV Kaggle (*Credit Card Fraud* / *PaySim*) s'il est présent dans `data/raw/`, ou génère un flux transactionnel synthétique réaliste (montants log-normaux, vélocité horaire, transactions internationales, ~3 % de fraude).

### 3.2 Transform & Data Quality (`src/etl/quality.py`)
1. **Pseudonymisation RGPD** : hachage `SHA-256(salt + ":" + customer_id)` puis suppression de `customer_id`.
2. **Déduplication & nettoyage** : suppression des valeurs nulles critiques et des doublons sur clés métier.
3. **Validation par contrat (`pandera`)** : vérification stricte des types, bornes positives (`close_price > 0`, `amount > 0`, `rate_value > 0`) et calcul des métriques de complétude.

### 3.3 Load (`src/etl/storage.py` & `src/etl/pipeline.py`)
* Chargement des tables propres dans **PostgreSQL** (ou SQLite en mode local).
* Archivage des journaux d'extraction et des rapports qualité dans **MongoDB** (ou Data Lake JSONL).
* Génération automatique du livrable [04_rapport_qualite_donnees.md](04_rapport_qualite_donnees.md).

---

## 4. Exécution et vérification

```bash
# Exécuter le pipeline ETL complet
python -m src.etl.pipeline

# Lancer les tests unitaires et fonctionnels Phase 2
pytest tests/test_etl.py -v
```
