# Phase 4 (`RNCP38919BC04`) — Support de présentation orale (Soutenance RNCP38919)

**Durée cible** : 20 minutes de présentation + 5 minutes de démo + questions du jury.

---

## Plan des slides

### Slide 1 — Titre & Positionnement
* **Titre** : Plateforme Data & IA de Gestion des Risques Financiers (*FinRisk Analytics*)
* **Candidat** : Data Engineer — Certification **RNCP38919** (`BC01` à `BC04`)

### Slide 2 — Contexte métier & Enjeux (`BC01`)
* Dispersion des flux (marchés, taux de change, transactions) et contrôles manuels.
* Objectif : automatiser la collecte, sécuriser les données (RGPD/LCEN/DORA) et industrialiser 2 cas d'usage IA (Fraude + Risque/Portefeuille).

### Slide 3 — Veille technologique, Réglementaire & Green IT (`BC01`)
* Choix justifiés : **PostgreSQL + MongoDB** (hybride), **Apache Airflow** (orchestration), **FastAPI** (exposition), **Docker + GitHub Actions** (CI/CD).
* Conformité : pseudonymisation `SHA-256` salée dès l'ETL, gestion des secrets `.env`, traçabilité NoSQL.
* Sobriété numérique : modèles tabulaires CPU frugaux, images `python:3.11-slim`.

### Slide 4 — Architecture technique & Modélisation (`BC02`)
* Schéma bout-en-bout : Sources (Stooq, ECB, Transactions) -> ETL Python (`pandera`) -> Stockage Hybride (SQL + NoSQL) -> IA -> API & Dashboard.
* Présentation du MLD SQL (`market_prices`, `fx_rates`, `transactions`, `portfolio_risk_metrics`) et des collections NoSQL (`extraction_logs`, `etl_quality_reports`, `fraud_alerts`).

### Slide 5 — Qualité des données & Résultats ETL (`BC02`)
* Contrats `pandera` bloquants et rapport qualité généré automatiquement (`100 %` de complétude sur les jeux validés, `0` doublon, pseudonymisation vérifiée).

### Slide 6 — Modèles d'IA & API REST (`BC03`)
* **Fraude** : `RandomForestClassifier` (`class_weight="balanced"`) + scoring temps réel via `POST /predict/fraud` (sécurisé par `X-API-Key`).
* **Risque & Portefeuille** : VaR 95 %, volatilité, ratio de Sharpe et optimisation Markowitz (`scipy.optimize`) via `GET /risk/portfolio`.

### Slide 7 — Orchestration, Conteneurisation & CI/CD (`BC03`)
* DAG Apache Airflow `finrisk_daily_risk_and_fraud_pipeline`.
* Pipeline GitHub Actions : `ruff check` + `pytest` (6 tests unitaires/fonctionnels) + build Docker.

### Slide 8 — Pilotage, Budget & Accompagnement (`BC04`)
* Pilotage agile en 4 sprints, matrice RACI, KPI de suivi.
* Budget maîtrisé : **25 900 €** en Build (stack 100 % open source) et **8 400 €/an** en Run.
* Plan de formation des équipes financières (sessions dashboard + interprétation des scores IA).

### Slide 9 — Démonstration en direct (5 min)
1. Lancer `pytest -v` pour prouver la fiabilité des tests.
2. Ouvrir l'API FastAPI (`/docs`) et tester `POST /predict/fraud` + `GET /risk/portfolio`.
3. Ouvrir le Dashboard Streamlit (`streamlit run src/dashboard/app.py`) et simuler une transaction suspecte.

### Slide 10 — Conclusion & Perspectives
* Bilan des compétences `BC01`–`BC04` validées.
* Ouvertures : streaming Kafka pour la fraude temps réel, déploiement Kubernetes managé, suivi de dérive des modèles (*data drift*).
