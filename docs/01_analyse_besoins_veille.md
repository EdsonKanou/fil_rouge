# Phase 1 (`RNCP38919BC01`) — Analyse des besoins et rapport de veille technologique & réglementaire

**Projet** : Plateforme Data & IA de Gestion des Risques Financiers — *FinRisk Analytics*  
**Rôle** : Data Engineer  
**Référentiel** : RNCP38919 — Bloc 1 (`BC01` : Concevoir le projet d'architecture de gestion de données)

---

## 1. Contexte organisationnel et problématique métier

**FinRisk Analytics** est une société fictive de gestion d'actifs et de services financiers (~80 collaborateurs), dont une direction **Risques, Conformité & Trading** de 8 analystes.

### Constats initiaux
* Les données de marché (actions, indices, devises), les indicateurs macroéconomiques (taux directeurs, taux de change) et les flux transactionnels sont dispersés dans des fichiers hétérogènes (CSV, APIs externes, logs JSON).
* Les contrôles de fraude et les calculs de risque (volatilité, *Value at Risk*) sont réalisés manuellement ou via des scripts isolés, sans traçabilité ni historisation centralisée.
* Le délai entre l'apparition d'une anomalie (transaction suspecte ou dérive de portefeuille) et l'alerte aux équipes financières est trop long.

### Objectif stratégique
Concevoir et déployer une architecture Data Engineering unifiée, sécurisée et automatisée capable de :
1. Collecter et fiabiliser des données financières multi-sources (structurées et semi-structurées).
2. Alimenter deux modèles d'IA opérationnels : **détection de fraude transactionnelle** et **gestion proactive des risques / optimisation de portefeuille**.
3. Exposer les résultats via une **API REST** et un **tableau de bord de pilotage** pour les équipes financières.

---

## 2. Analyse des flux financiers et besoins des services de gestion des risques

### 2.1 Cartographie des flux de données

| Flux | Source type (données ouvertes) | Format | Fréquence | Besoin métier associé |
| :--- | :--- | :--- | :--- | :--- |
| **Données de marché (OHLCV)** | Stooq (actions, indices, FX, crypto) / Alpha Vantage | CSV / JSON | Quotidienne (batch) | Calcul de rendements, volatilité, VaR, optimisation de portefeuille |
| **Données macro & taux de change** | ECB Data Portal API (séries EXR), FRED API | JSON / CSV | Quotidienne / Hebdo | Valorisation multi-devises, contexte macroéconomique |
| **Flux transactionnels** | Datasets ouverts (Kaggle *Credit Card Fraud*, *PaySim*) simulant des flux | CSV / JSON | Micro-batch / API | Scoring de fraude en quasi-temps réel, journalisation des alertes |
| **Logs & métadonnées techniques** | Sorties d'ingestion, rapports qualité, artefacts IA | JSON | À chaque exécution | Auditabilité, traçabilité réglementaire, monitoring |

### 2.2 Besoins exprimés par les parties prenantes
* **Direction des Risques** : Disposer chaque matin d'indicateurs consolidés (VaR à 95 % / 99 %, volatilité annualisée, ratio de Sharpe, allocation optimale) et d'alertes en cas de dépassement de seuil.
* **Équipe Conformité / Lutte anti-fraude** : Détecter automatiquement les transactions atypiques avec un score de probabilité, conserver un historique d'audit sans exposer de données personnelles en clair.
* **Direction Technique (DSI)** : Avoir une architecture modulaire, testée, conteneurisée, orchestrée (Apache Airflow) et déployable via CI/CD.

---

## 3. Veille technologique

### 3.1 Stockage hybride : SQL + NoSQL
* **Besoin** : Gérer à la fois des séries temporelles/transactions fortement structurées (intégrité transactionnelle, jointures analytiques) et des payloads bruts hétérogènes (réponses API JSON, logs, alertes).
* **Comparatif & choix** :
  * **Base relationnelle (SQL) — PostgreSQL** : Standard open-source robuste, support natif des contraintes d'intégrité, indexation performante sur séries temporelles et requêtes analytiques (agrégations, fenêtres glissantes).
  * **Base orientée documents (NoSQL) — MongoDB** : Stockage natif BSON/JSON idéal pour archiver les réponses brutes des APIs financières (*Data Lake* opérationnel), les logs d'exécution ETL et les alertes semi-structurées sans figer de schéma rigide.

### 3.2 Extraction, Transformation, Chargement (ETL) & Qualité
* **Python (`pandas`, `requests`, `pandera`)** : Écosystème de référence en Data Engineering & Finance. `pandera` permet de formaliser des contrats de données (*data contracts*) pour bloquer ou isoler les anomalies avant insertion.

### 3.3 Orchestration : Apache Airflow
* **Comparatif** : Face à des solutions plus légères (Prefect, Dagster) ou de simples tâches `cron`, **Apache Airflow** s'impose comme le standard industriel pour l'orchestration de DAGs (*Directed Acyclic Graphs*) : gestion des dépendances entre tâches, reprises sur erreur (*retries*), journalisation centralisée, planification et interface de supervision.

### 3.4 Modélisation IA & Exposition
* **`scikit-learn` & `scipy`** : Choix de modèles supervisés interprétables et frugaux (`RandomForest` / `HistGradientBoosting` pour la fraude) et d'optimisation convexe (`scipy.optimize` pour Markowitz / VaR), évitant le coût énergétique et la complexité de réseaux de neurones profonds injustifiés sur données tabulaires.
* **FastAPI** : Framework Python asynchrone générant automatiquement la documentation OpenAPI/Swagger et validant les schémas d'entrée/sortie via `Pydantic`.

### 3.5 Conteneurisation & CI/CD
* **Docker & Docker Compose** : Isolation des services (PostgreSQL, MongoDB, Airflow, API, Dashboard) garantissant la reproductibilité entre développement et production.
* **GitHub Actions** : Automatisation du lint (`ruff`), des tests (`pytest`) et de la vérification des builds Docker à chaque commit.

---

## 4. Veille réglementaire (Secteur financier & Données)

| Réglementation / Norme | Champ d'application | Exigences clés pour le projet | Mesures techniques retenues |
| :--- | :--- | :--- | :--- |
| **RGPD** (Règlement Général sur la Protection des Données) | Données personnelles et transactionnelles des clients | Minimisation des données, pseudonymisation, durée de conservation limitée, sécurité dès la conception (*Privacy by Design*) | Hachage salé (`SHA-256` + sel secret) des identifiants clients/cartes dès l'étape ETL ; aucune donnée nominative stockée en clair ; séparation des environnements |
| **LCEN** (Loi pour la Confiance dans l'Économie Numérique) | Services numériques, APIs et conservation des logs | Traçabilité des accès, conservation sécurisée des journaux techniques, transparence | Journalisation horodatée des appels API et exécutions ETL dans MongoDB ; authentification par clé API |
| **DORA** (*Digital Operational Resilience Act* — UE 2022/2554) | Résilience opérationnelle numérique du secteur financier | Maîtrise des risques TIC, tests réguliers, traçabilité des incidents et continuité d'activité | Tests automatisés (`pytest`) en CI/CD, conteneurisation reproductible, mécanismes de *retry* Airflow et gestion des erreurs réseau |
| **Bâle III / MiFID II** (bonnes pratiques risque & transparence) | Gestion des risques bancaires et marchés financiers | Auditabilité des modèles de risque, traçabilité des données historiques utilisées pour les calculs | Conservation des snapshots bruts dans MongoDB, versioning des modèles IA et explication des métriques (VaR, Sharpe) |

---

## 5. Synthèse et recommandations issues de la veille

1. **Adopter un stockage hybride PostgreSQL + MongoDB** pour concilier rigueur analytique/réglementaire et souplesse d'ingestion des flux bruts.
2. **Intégrer la conformité RGPD dès l'ETL** (pseudonymisation systématique avant persistance en base analytique).
3. **Privilégier des modèles IA tabulaires frugaux et auditables** plutôt que des architectures lourdes, afin de répondre à la fois aux exigences d'explicabilité financière et de sobriété numérique.
