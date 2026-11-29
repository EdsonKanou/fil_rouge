# Projet Fil Rouge DE — Gestion des Risques Financiers (RNCP38919)

Architecture Data Engineering complète pour la collecte, le stockage hybride, l'analyse, la détection de fraude et la gestion des risques financiers.

---

## Tableau de suivi des livrables (RNCP38919)

| Bloc / Phase | Livrable attendu | Fichier / Emplacement | Statut |
| :--- | :--- | :--- | :--- |
| **BC01 — Phase 1** | Analyse des besoins & rapport de veille réglementaire (LCEN, RGPD, normes financières) | [docs/01_analyse_besoins_veille.md](docs/01_analyse_besoins_veille.md) | ✅ Fait |
| **BC01 — Phase 1** | Cahier des charges validé avec recommandations (périmètre, sécurité, impact écologique) | [docs/02_cahier_des_charges.md](docs/02_cahier_des_charges.md) | ✅ Fait |
| **BC02 — Phase 2** | Scripts de collecte & processus ETL sécurisés | [src/extract/](src/extract/) & [src/etl/](src/etl/) | ✅ Fait |
| **BC02 — Phase 2** | Documentation modélisation des données (SQL/NoSQL) & procédures ETL | [docs/03_architecture_etl_modelisation.md](docs/03_architecture_etl_modelisation.md) | ✅ Fait |
| **BC02 — Phase 2** | Environnement de stockage hybride (PostgreSQL + MongoDB) & rapport qualité des données | [infra/docker-compose.yml](infra/docker-compose.yml) & [docs/04_rapport_qualite_donnees.md](docs/04_rapport_qualite_donnees.md) | ✅ Fait |
| **BC03 — Phase 3** | API FastAPI & modèles d'IA (fraude + risque/portefeuille) + tests | [src/api/](src/api/), [src/models/](src/models/), [tests/](tests/) | ✅ Fait |
| **BC03 — Phase 3** | Conteneurisation, scripts de déploiement & pipeline CI/CD | [infra/](infra/), [.github/workflows/](.github/workflows/) | ✅ Fait |
| **BC03 — Phase 3** | Documentation technique de l'API et des modèles d'IA | [docs/05_documentation_api_ia.md](docs/05_documentation_api_ia.md) | ✅ Fait |
| **BC04 — Phase 4** | Rapport de pilotage, plan de gouvernance, analyse budgétaire & formation | [docs/06_pilotage_gouvernance_budget.md](docs/06_pilotage_gouvernance_budget.md) | ✅ Fait |
| **BC04 — Phase 4** | Dashboard de reporting & support de soutenance orale | [src/dashboard/](src/dashboard/) & [docs/07_presentation_soutenance.md](docs/07_presentation_soutenance.md) | ✅ Fait |

---

## Arborescence du projet

```text
.
├── .github/workflows/   # Pipeline CI/CD (GitHub Actions)
├── data/
│   ├── raw/             # Données brutes téléchargées (git-ignored)
│   └── processed/       # Données nettoyées / prêtes pour l'IA (git-ignored)
├── docs/                # Livrables documentaires RNCP38919 (BC01 -> BC04)
├── infra/               # Dockerfiles, docker-compose.yml, init SQL
├── src/
│   ├── extract/         # Collecte (Stooq, ECB, FRED/AlphaVantage, Kaggle)
│   ├── etl/             # Nettoyage, anonymisation RGPD, validation qualité, chargement
│   ├── models/          # Entraînement et inférence IA (Fraude & Risque)
│   ├── api/             # API REST FastAPI
│   └── dashboard/       # Reporting visuel (Streamlit)
└── tests/               # Tests unitaires et fonctionnels (pytest)
```
