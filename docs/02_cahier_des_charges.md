# Phase 1 (`RNCP38919BC01`) — Cahier des charges et recommandations

**Projet** : Plateforme Data & IA de Gestion des Risques Financiers — *FinRisk Analytics*  
**Rôle** : Data Engineer  
**Référentiel** : RNCP38919 — Bloc 1 (`BC01`)

---

## 1. Objet et périmètre du projet

Le présent cahier des charges définit les spécifications fonctionnelles, techniques, sécuritaires et environnementales de la plateforme de gestion des risques financiers de **FinRisk Analytics**.

### Dans le périmètre (In-Scope)
* **Collecte automatisée** de données financières ouvertes : prix de marché (Stooq), taux de change/macro (ECB), flux transactionnels (dataset ouvert type Kaggle *Credit Card Fraud* / *PaySim*).
* **Pipeline ETL** : nettoyage, normalisation, pseudonymisation RGPD, contrôle qualité automatisé et chargement dans un stockage hybride (**PostgreSQL** + **MongoDB**).
* **Orchestration** des flux par **Apache Airflow** (DAGs planifiés).
* **Modèles d'IA** :
  * Détection de fraude transactionnelle (classification binaire).
  * Gestion des risques & optimisation de portefeuille (volatilité, VaR, ratio de Sharpe, allocation Markowitz).
* **Exposition & Reporting** : API REST (**FastAPI**) + Dashboard (**Streamlit**) + tests automatisés (**pytest**) + pipeline CI/CD (**GitHub Actions**) + conteneurisation (**Docker**).

### Hors périmètre (Out-of-Scope)
* Connexion à des flux bancaires réels de production soumis au secret bancaire.
* Exécution automatique d'ordres de bourse (*trading algorithmique*).
* Déploiement sur infrastructure cloud payante (solution conçue pour être 100 % reproductible en local via Docker / Python).

---

## 2. Architecture technique cible

```mermaid
flowchart LR
    subgraph Sources["Sources de données"]
        S1["Stooq (Marchés CSV)"]
        S2["ECB API (Taux FX)"]
        S3["Transactions (Kaggle / Flux)"]
    end

    subgraph Orchestration["Apache Airflow (DAGs)"]
        E["Extract"] --> T["Transform + Qualité (Pandera) + RGPD"]
        T --> L["Load Hybride"]
    end

    subgraph Storage["Stockage Hybride"]
        PG[("PostgreSQL (SQL)\nSéries marché, Transactions scorées, KPI")]
        MG[("MongoDB (NoSQL)\nPayloads bruts, Logs, Alertes fraude")]
    end

    subgraph AI_API["IA & Exposition"]
        M1["Modèle Fraude (scikit-learn)"]
        M2["Modèle Risque / Portefeuille (scipy)"]
        API["FastAPI (REST + Swagger)"]
        UI["Dashboard Streamlit"]
    end

    Sources --> E
    L --> PG
    L --> MG
    PG --> M1
    PG --> M2
    M1 --> API
    M2 --> API
    PG --> UI
    API --> UI
```

---

## 3. Spécifications fonctionnelles

| ID | Exigence fonctionnelle | Priorité | Critère d'acceptation |
| :--- | :--- | :--- | :--- |
| **EF-01** | Ingestion des cours de marché et taux de change | Haute | Extraction sans erreur des actifs cibles et stockage brut + structuré |
| **EF-02** | Ingestion et pseudonymisation des transactions | Haute | Aucun identifiant client en clair en base analytique ; hash salé appliqué |
| **EF-03** | Contrôle qualité des données (Data Quality) | Haute | Génération automatique d'un rapport qualité (complétude, doublons, types) |
| **EF-04** | Scoring de fraude sur transaction | Haute | Endpoint API `/predict/fraud` retournant probabilité + alerte binaire |
| **EF-05** | Calcul de risque et optimisation de portefeuille | Haute | Endpoint API `/risk/portfolio` retournant VaR, volatilité, Sharpe et poids |
| **EF-06** | Orchestration planifiée des pipelines | Moyenne | DAG Airflow exécutant Extract -> Transform -> Load -> Score |
| **EF-07** | Visualisation pour les équipes financières | Moyenne | Dashboard Streamlit affichant KPI de risque et alertes de fraude |

---

## 4. Spécifications non fonctionnelles : Sécurité, RGPD & Impact écologique

### 4.1 Sécurisation des données et conformité (RGPD / LCEN)
* **Gestion des secrets** : Aucun mot de passe, sel de hachage ou clé API en dur dans le code source. Utilisation de variables d'environnement (`.env` exclu de Git via `.gitignore`).
* **Pseudonymisation** : Application d'un hachage cryptographique `SHA-256` avec sel (`RGPD_HASH_SALT`) sur les identifiants sensibles avant écriture dans PostgreSQL.
* **Principe de moindre privilège** : Utilisateurs applicatifs dédiés sur PostgreSQL, accès à l'API protégé par clé d'API (`X-API-Key`) sur les routes sensibles.
* **Traçabilité** : Journalisation structurée des exécutions ETL et des alertes dans MongoDB.

### 4.2 Prise en compte de l'impact écologique (Green IT)
* **Sobriété algorithmique** : Utilisation de modèles statistiques et tabulaires légers (`scikit-learn`, `scipy`) entraînés en quelques secondes sur CPU, évitant le recours au Deep Learning énergivore sur GPU.
* **Optimisation des flux** : Traitement **incrémental / batch quotidien** pour les données de marché (pas de polling continu inutile) et filtrage dès l'ingestion pour ne stocker que les colonnes utiles en SQL.
* **Conteneurs légers** : Images Docker basées sur `python:3.11-slim` pour limiter l'empreinte disque, mémoire et réseau lors des builds CI/CD.

---

## 5. Découpage en phases et livrables (Alignement RNCP38919)

| Phase | Bloc RNCP | Livrables principaux |
| :--- | :--- | :--- |
| **Phase 1 — Conception** | `BC01` | Analyse des besoins & veille réglementaire ; Cahier des charges validé |
| **Phase 2 — Architecture Technique** | `BC02` | Scripts d'extraction & ETL ; Stockage hybride PostgreSQL/MongoDB ; Documentation modélisation & rapport qualité |
| **Phase 3 — Déploiement & IA** | `BC03` | Modèles IA (fraude + risque) ; API FastAPI ; DAG Airflow ; Tests `pytest` ; Docker & CI/CD ; Doc technique |
| **Phase 4 — Pilotage** | `BC04` | Rapport de pilotage, gouvernance, budget, KPI, plan de formation ; Dashboard & Soutenance |

---

## 6. Recommandations architecturales validées

1. **Architecture duale portable** : Développer le cœur applicatif avec une couche d'abstraction permettant l'exécution complète via **Docker Compose** (PostgreSQL + MongoDB + Airflow + FastAPI + Streamlit) tout en conservant un **mode local autonome** (SQLite + JSON) pour les tests unitaires et la CI/CD rapide.
2. **Contrôle qualité bloquant en ETL** : Valider systématiquement les schémas avec `pandera` avant chargement afin de garantir l'intégrité des calculs financiers (absence de `NaN` ou de prix négatifs).
3. **Documentation vivante** : Maintenir les schémas OpenAPI (FastAPI) et les rapports qualité générés automatiquement par le code.
