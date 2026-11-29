# Phase 4 (`RNCP38919BC04`) — Rapport de pilotage, gouvernance, budget et formation

**Projet** : FinRisk Analytics — Gestion des Risques Financiers  
**Rôle** : Data Engineer / Chef de projet technique  
**Référentiel** : RNCP38919 — Bloc 4 (`BC04` : Pilotage du projet d'architecture technique de gestion de données)

---

## 1. Structure organisationnelle et pilotage agile

### 1.1 Gouvernance & Matrice RACI

| Activité / Livrable | Data Engineer (Lead) | Risk Manager (Métier) | DPO / Conformité | DSI / Ops |
| :--- | :---: | :---: | :---: | :---: |
| Cadrage & Cahier des charges (`BC01`) | **R / A** | **C** | **C** | **I** |
| Modélisation SQL/NoSQL & ETL (`BC02`) | **R / A** | **I** | **C** | **C** |
| Conformité RGPD & Pseudonymisation | **R** | **I** | **A** | **C** |
| Modèles IA, API & CI/CD (`BC03`) | **R / A** | **C** | **I** | **C** |
| Formation & Reporting (`BC04`) | **R** | **A** | **I** | **I** |

*(R = Responsable, A = Approbateur, C = Consulté, I = Informé)*

### 1.2 Planification agile (4 Sprints de 2 semaines)
* **Sprint 1 (S1–S2)** : Analyse des besoins, veille réglementaire (RGPD/LCEN/DORA), cahier des charges (`BC01`).
* **Sprint 2 (S3–S4)** : Mise en place du stockage hybride PostgreSQL/MongoDB, scripts d'extraction et pipeline ETL avec validation `pandera` (`BC02`).
* **Sprint 3 (S5–S6)** : Entraînement des modèles IA (fraude + Markowitz/VaR), développement FastAPI, DAG Apache Airflow, tests `pytest` et CI/CD (`BC03`).
* **Sprint 4 (S7–S8)** : Dashboard Streamlit, recette métier, formation des équipes financières et soutenance finale (`BC04`).

---

## 2. Indicateurs clés de performance (KPI)

| Catégorie | KPI | Cible | Fréquence de suivi |
| :--- | :--- | :---: | :--- |
| **Qualité des données** | Taux de complétude ETL (`pandera`) | `>= 99,5 %` | Quotidienne |
| **Qualité des données** | Taux de doublons résiduels en SQL | `0 %` | Quotidienne |
| **Performance IA (Fraude)** | ROC-AUC sur jeu de validation | `>= 0,80` | Hebdomadaire |
| **Performance IA (Fraude)** | Latence d'inférence `/predict/fraud` | `< 150 ms` | Continue |
| **Fiabilité Ops (DORA)** | Taux de succès des DAGs Airflow | `>= 99 %` | Quotidienne |
| **Adoption métier** | Taux d'utilisation du dashboard par l'équipe Risques | `100 %` (8/8 analystes) | Mensuelle |

---

## 3. Analyse budgétaire prévisionnelle (Projet pilote 8 semaines + Run annuel)

### 3.1 Coûts de construction (Build — 8 semaines)

| Poste | Détail | Coût estimé (EUR) |
| :--- | :--- | :---: |
| **Ressources humaines** | 1 Data Engineer (40 j × 550 €/j) | 22 000 € |
| **Accompagnement métier & DPO** | Risk Manager + DPO (6 j × 650 €/j) | 3 900 € |
| **Licences logicielles** | Stack 100 % Open Source (Python, PostgreSQL, MongoDB, Airflow, FastAPI, Streamlit) | 0 € |
| **Sources de données** | Données ouvertes (Stooq, ECB API, Kaggle) | 0 € |
| **Total Build** | | **25 900 €** |

### 3.2 Coûts d'exploitation annuels (Run — Infrastructure cible)

| Poste | Détail | Coût annuel (EUR) |
| :--- | :--- | :---: |
| **Hébergement VM / Conteneurs** | 1 serveur 4 vCPU / 16 Go RAM (~120 €/mois) | 1 440 € |
| **Sauvegardes & Stockage** | Snapshots PostgreSQL / MongoDB (~30 €/mois) | 360 € |
| **Maintenance & MCO** | 12 jours/an Data Engineer (mises à jour, ré-entraînement) | 6 600 € |
| **Total Run / an** | | **8 400 €** |

**ROI attendu** : Réduction estimée de 70 % du temps de préparation manuelle des reportings de risque (~1,5 j/semaine économisé pour l'équipe Risques) et détection précoce des transactions frauduleuses.

---

## 4. Plan de formation et d'accompagnement des équipes financières

1. **Session 1 — Prise en main du Dashboard Streamlit (2h)** : lecture des indicateurs VaR 95 %, ratio de Sharpe, allocation Markowitz et traitement des alertes de fraude.
2. **Session 2 — Compréhension des modèles IA & limites (1h30)** : interprétation des scores de probabilité de fraude (`LOW`/`MEDIUM`/`HIGH`), gestion des faux positifs et procédure d'escalade conformité.
3. **Support & Documentation** : guide utilisateur intégré, documentation Swagger (`/docs`) pour les analystes quantitatifs et canal de support dédié pendant les 4 semaines post-déploiement (*hypercare*).
