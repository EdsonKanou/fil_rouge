# Guide complet de soutenance orale & démonstration (RNCP38919)

Ce document est ton **script de soutenance** et ton **guide de comportement en démo** pour présenter le projet **FinRisk Analytics** devant le jury.

---

## 1. Structure de ton discours oral (20 minutes)

### Introduction (2 min) — Poser le cadre
> « Bonjour, je vais vous présenter mon projet fil rouge de Data Engineer intitulé **FinRisk Analytics**, portant sur la **gestion des risques financiers**.  
> L'objectif était de concevoir, bâtir, déployer et piloter une architecture complète capable de collecter des données financières hétérogènes, de les sécuriser et d'alimenter deux cas d'usage IA : la **détection de fraude transactionnelle** et l'**optimisation de portefeuille / gestion des risques**.  
> J'ai structuré le projet selon les 4 blocs du référentiel **RNCP38919**. »

### Partie 1 : Conception & Conformité — `BC01` (4 min)
* **Problématique** : Données dispersées (marchés, taux de change, transactions), traitements manuels lents, risques de non-conformité.
* **Veille & Choix** :
  * Stockage hybride **PostgreSQL** (analytique structuré) + **MongoDB** (logs et JSON semi-structurés).
  * **Apache Airflow** pour l'orchestration quotidienne.
  * **FastAPI** + **Docker** + **GitHub Actions** pour l'industrialisation.
* **Sécurité & RGPD** : Pseudonymisation irréversible (`SHA-256` salé) des identifiants clients dès l'ETL, aucune donnée sensible en clair en base SQL, secrets externalisés dans `.env`.
* **Impact écologique (Green IT)** : Modèles tabulaires CPU légers (`scikit-learn`, `scipy`) plutôt que du Deep Learning sur GPU ; exécution batch quotidienne plutôt que du polling continu ; images Docker `python:3.11-slim`.

### Partie 2 : Architecture Technique & ETL — `BC02` (5 min)
* **Collecte (`src/extract/`)** :
  * Cours de marché (format Stooq) et taux de change réels via l'**API ECB Data Portal**.
  * Transactions financières (compatibles Kaggle *PaySim* / *Credit Card Fraud*), avec mécanisme de **fallback résilient** si une API externe est indisponible.
* **ETL & Qualité (`src/etl/`)** :
  * Contrats de données stricts avec **`pandera`** (vérification des types, prix et montants `> 0`, déduplication sur clés métier).
  * Génération automatique du **rapport qualité** (`docs/04_rapport_qualite_donnees.md`) : **100 % de complétude** sur 900 lignes marché, 240 taux de change et 2 500 transactions.
* **Stockage hybride** : Architecture duale compatible **PostgreSQL + MongoDB** (Docker) et **mode local autonome** (SQLite + Data Lake JSONL) pour garantir la portabilité.

### Partie 3 : IA, API, Airflow & CI/CD — `BC03` (5 min)
* **Modèle 1 — Détection de fraude** : `RandomForestClassifier` (`class_weight="balanced"`) intégré dans un `Pipeline` `scikit-learn` (`StandardScaler` + `OneHotEncoder`). Les alertes sont journalisées en NoSQL (`fraud_alerts`).
* **Modèle 2 — Risque & Portefeuille** : Calcul de rendement annualisé, volatilité, **VaR historique 95 %**, ratio de Sharpe et optimisation de **Markowitz** via `scipy.optimize`.
* **API FastAPI** : Endpoints `/health`, `/predict/fraud`, `/risk/portfolio`, `/alerts/fraud`, `/pipeline/run`, protégés par clé API (`X-API-Key`).
* **Orchestration & CI/CD** :
  * DAG Airflow `finrisk_daily_risk_and_fraud_pipeline` (`Extract/ETL >> [Fraude, Risque]`).
  * Pipeline **GitHub Actions** exécutant `ruff check`, `pytest` (**6/6 tests passés**) et le build Docker à chaque push.

### Partie 4 : Pilotage, Budget & Formation — `BC04` (4 min)
* **Pilotage agile** : 4 sprints de 2 semaines, matrice **RACI** (Data Engineer, Risk Manager, DPO, DSI), KPI suivis quotidiennement (complétude `>= 99,5 %`, latence API `< 150 ms`, succès DAG `>= 99 %`).
* **Budget maîtrisé** : Stack 100 % open source (`0 €` de licences). Coût de construction estimé à **25 900 €** et exploitation annuelle à **8 400 €/an**.
* **Conduite du changement** : 2 sessions de formation prévues pour les 8 analystes financiers (lecture VaR/Markowitz sur le dashboard + interprétation des scores de fraude).

---

## 2. Protocole de démonstration en direct (5 minutes)

### Avant de passer devant le jury (Check-list 5 min avant)
1. **Ferme tout ce qui est inutile** (onglets perso, notifications Windows en mode "Ne pas déranger").
2. **Ouvre 2 terminaux prêts** dans `C:\Users\hp\Desktop\ECE\M2\RNCP` :
   * Terminal 1 (API) : `.\.venv\Scripts\uvicorn.exe src.api.main:app --reload`
   * Terminal 2 (Dashboard) : `.\.venv\Scripts\streamlit.exe run src/dashboard/app.py`
3. **Ouvre 3 onglets dans ton navigateur** :
   * Onglet 1 : `http://127.0.0.1:8000/docs` (Swagger FastAPI)
   * Onglet 2 : `http://localhost:8501` (Dashboard Streamlit)
   * Onglet 3 : `https://github.com/EdsonKanou/fil_rouge/actions` (preuve CI/CD)

### Déroulé exact de la démo (à voix haute)
1. **Prouver la qualité du code (30 sec)** : dans un terminal, lance `.\.venv\Scripts\pytest.exe -v` -> montre les **6 tests qui passent au vert**.
2. **Montrer le Dashboard métier (2 min)** :
   * Passe sur Streamlit (`http://localhost:8501`).
   * Clique sur **"Exécuter ETL + Modèles IA"** (dans la barre latérale) pour montrer l'exécution bout-en-bout.
   * Commente le graphique d'allocation **Markowitz** et le tableau des **alertes de fraude**.
   * Utilise le **Simulateur de Scoring Fraude** en bas : teste une transaction suspecte (ex. `1500 €`, `crypto_exchange`, `International = coché`, `Vélocité = 5`) et montre le passage en `HIGH`.
3. **Montrer l'API & la sécurité (1 min 30)** :
   * Passe sur Swagger (`http://127.0.0.1:8000/docs`).
   * Montre que `POST /predict/fraud` demande un `X-API-Key` (si tu mets une mauvaise clé -> `401 Unauthorized`, avec `finrisk_dev_api_key` -> `200 OK`).
4. **Montrer l'industrialisation GitHub Actions (1 min)** :
   * Affiche l'onglet GitHub Actions pour prouver le pipeline CI/CD automatisé.

---

## 3. Comment te comporter pendant la démo (Attitude Pro)

* **Parle pendant que ça charge** : ne laisse jamais un blanc de 10 secondes si un script tourne. Explique *ce qui se passe sous le capot* (« Là, l'ETL valide les schémas avec Pandera et pseudonymise les IDs en SHA-256 avant de charger la base... »).
* **Garde le contrôle en cas d'imprévu ("Plan B")** :
  * *Si une API externe (Stooq/ECB) ne répond pas* : souris et explique que c'est **prévu par design** ! Ton mécanisme de fallback garantit la continuité de service (exigence **DORA**) et journalise l'incident en NoSQL.
  * *Si un écran plante ou que le Wi-Fi coupe* : ne panique pas, bascule sur les résultats déjà en base locale (`SQLite` + `JSONL`) et appuie-toi sur tes rapports générés (`docs/04_rapport_qualite_donnees.md`).
* **Adopte la posture "Data Engineer Lead"** : ne dis pas juste *"j'ai codé ça"*, dis *"j'ai fait ce choix d'architecture parce que..."* (justifie toujours par la **sécurité**, la **maintenabilité** ou le **coût/Green IT**).

---

## 4. Questions probables du jury & réponses clés

| Question du jury | Réponse attendue |
| :--- | :--- |
| **Pourquoi utiliser à la fois SQL et NoSQL ?** | SQL (PostgreSQL) garantit l'intégrité, les contraintes d'unicité et les agrégations financières rapides. NoSQL (MongoDB) stocke sans schéma rigide les logs d'API, rapports qualité et alertes semi-structurées. |
| **Comment garantissez-vous la conformité RGPD ?** | Aucun identifiant client en clair n'entre dans la base analytique : `customer_id` est haché en `SHA-256` avec un sel secret (`RGPD_HASH_SALT`) dès l'étape Transform, puis supprimé. |
| **Pourquoi ne pas avoir utilisé du Deep Learning pour la fraude ?** | Sur données tabulaires financières, un `RandomForest` est rapide, frugal en CPU (Green IT), performant sur classes déséquilibrées et plus facilement explicable aux équipes conformité. |
| **Comment passer de votre mode local à la production Docker ?** | Il suffit de lancer `docker compose -f infra/docker-compose.yml up -d` : `HybridStorage` détecte automatiquement PostgreSQL et MongoDB et bascule dessus sans changer une ligne de code. |
