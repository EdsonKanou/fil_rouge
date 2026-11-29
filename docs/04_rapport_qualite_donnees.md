# Phase 2 (`RNCP38919BC02`) — Rapport sur la qualité des données collectées

**Projet** : FinRisk Analytics — Gestion des Risques Financiers  
**Date d'exécution ETL** : 2026-11-29 12:05 UTC  
**Backend de stockage actif** : `local (SQLite + JSONL Data Lake)`

---

## 1. Synthèse des contrôles qualité (Pandera)

| Jeu de données | Lignes brutes | Lignes valides | Cellules nulles | Doublons supprimés | Complétude | Statut schéma |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `market_prices` | 900 | 900 | 0 | 0 | 100.0 % | **PASSED** |
| `fx_rates` | 240 | 240 | 0 | 0 | 100.0 % | **PASSED** |
| `transactions` | 2500 | 2500 | 0 | 0 | 100.0 % | **PASSED** |

---

## 2. Règles d'intégrité et sécurité appliquées

1. **Contrats de schéma (`pandera`)** :
   * `market_prices` : prix OHLC strictement positifs (`> 0`), volume `>= 0`, unicité sur `(symbol, trade_date)`.
   * `fx_rates` : taux de change strictement positifs (`> 0`), unicité sur `(base_currency, quote_currency, rate_date)`.
   * `transactions` : montants strictement positifs (`> 0`), vélocité `>= 1`, unicité sur `transaction_id`.
2. **Conformité RGPD (*Privacy by Design*)** :
   * Le champ nominatif `customer_id` est systématiquement transformé en `customer_pseudo_id` via hachage `SHA-256` salé (64 caractères hexadécimaux) avant toute écriture en base SQL.
   * La colonne source `customer_id` est supprimée du flux analytique.
3. **Traçabilité NoSQL** :
   * Chaque exécution ETL enregistre les métadonnées d'extraction et ce rapport qualité dans la collection `etl_logs` (MongoDB / Data Lake JSONL).
