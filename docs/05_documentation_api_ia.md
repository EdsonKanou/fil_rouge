# Phase 3 (`RNCP38919BC03`) — Documentation technique de l'API, des modèles d'IA et du déploiement

**Projet** : FinRisk Analytics — Gestion des Risques Financiers  
**Rôle** : Data Engineer  
**Référentiel** : RNCP38919 — Bloc 3 (`BC03` : Déploiement de la solution d'analyse de données intégrant l'IA)

---

## 1. Modèles d'Intelligence Artificielle (`src/models/`)

### 1.1 Détection de fraude transactionnelle (`fraud_model.py`)
* **Algorithme** : `RandomForestClassifier` (`n_estimators=120`, `max_depth=10`, `class_weight="balanced"`) encapsulé dans un `Pipeline` `scikit-learn` avec `ColumnTransformer` (`StandardScaler` pour les variables numériques + `OneHotEncoder` pour les variables catégorielles).
* **Variables d'entrée** : `amount`, `velocity_1h`, `is_international`, `tx_type`, `merchant_category`.
* **Sortie & seuils de risque** :
  * Probabilité `[0.0, 1.0]`
  * Niveaux d'alerte : `LOW` (`< 0.40`), `MEDIUM` (`0.40 - 0.74`), `HIGH` (`>= 0.75`).
* **Traçabilité** : les métriques (`roc_auc`, `precision`, `recall`, `f1`) sont enregistrées dans la collection NoSQL `model_registry`, et les alertes positives dans `fraud_alerts`.

### 1.2 Gestion des risques & optimisation de portefeuille (`risk_portfolio.py`)
* **Métriques calculées** sur les rendements quotidiens (`market_prices`) :
  * **Rendement annualisé** (`252` jours ouvrés)
  * **Volatilité annualisée** ($\sigma \times \sqrt{252}$)
  * **Value at Risk historique à 95 % (VaR 95 %)** : 5e percentile des rendements quotidiens
  * **Ratio de Sharpe** (taux sans risque par défaut `2 %`)
* **Optimisation de Markowitz (`scipy.optimize.minimize`, méthode `SLSQP`)** :
  * Maximise le ratio de Sharpe du portefeuille sous contraintes : $\sum w_i = 1$ et $0 \le w_i \le 1$ (sans vente à découvert).
  * Résultats persistés dans la table SQL `portfolio_risk_metrics` et archivés dans la collection NoSQL `risk_snapshots`.

---

## 2. API REST FastAPI (`src/api/main.py`)

Documentation interactive Swagger accessible sur `/docs` après démarrage (`uvicorn src.api.main:app --reload`).

| Méthode | Endpoint | Auth (`X-API-Key`) | Description |
| :--- | :--- | :---: | :--- |
| `GET` | `/health` | Non | État de l'API et backend de stockage actif |
| `POST` | `/predict/fraud` | Oui | Scoring de fraude en temps réel sur une transaction |
| `GET` | `/risk/portfolio` | Non | Calcul VaR, volatilité, Sharpe et poids Markowitz |
| `GET` | `/alerts/fraud` | Oui | Dernières alertes de fraude journalisées en NoSQL |
| `POST` | `/pipeline/run` | Oui | Déclenchement manuel complet : ETL -> Fraude -> Risque |

---

## 3. Orchestration Apache Airflow (`src/airflow/dags/finrisk_dag.py`)

* **DAG ID** : `finrisk_daily_risk_and_fraud_pipeline`
* **Planification** : `0 6 * * 1-5` (du lundi au vendredi à 06h00 UTC), avec `retries=2`.
* **Graphe d'exécution** :
  `extract_transform_load_hybrid` >> [`train_and_score_fraud_model`, `compute_portfolio_risk_markowitz`]

---

## 4. Conteneurisation & CI/CD

* **Conteneurisation** :
  * [infra/Dockerfile.api](file:///c:/Users/hp/Desktop/ECE/M2/RNCP/infra/Dockerfile.api) basé sur `python:3.11-slim`.
  * [infra/docker-compose.yml](file:///c:/Users/hp/Desktop/ECE/M2/RNCP/infra/docker-compose.yml) orchestre `postgres`, `mongo` et `airflow`.
* **Pipeline CI/CD** ([.github/workflows/ci.yml](file:///c:/Users/hp/Desktop/ECE/M2/RNCP/.github/workflows/ci.yml)) :
  1. Lint statique avec `ruff check src tests`.
  2. Exécution des tests unitaires et fonctionnels (`pytest -v`).
  3. Validation du build de l'image Docker `finrisk-api:ci`.
