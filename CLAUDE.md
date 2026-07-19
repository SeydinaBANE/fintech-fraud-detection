# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

# Fraud Detection — Fintech Afrique de l'Ouest

Système de détection de fraude financière en temps réel combinant XGBoost, MLflow, FastAPI, Claude Haiku et Streamlit.

---

## Prérequis / Prerequisites

- Python 3.11 (géré par `.python-version`)
- `uv` (gestionnaire de paquets)
- Docker (pour PostgreSQL)
- Clé API OpenRouter (`OPENROUTER_API_KEY`)

---

## Variables d'environnement / Environment Variables

Fichier `.env` requis à la racine :

```
OPENROUTER_API_KEY=...
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
DB_HOST=localhost
DB_PORT=5433
DB_NAME=fintech
DB_USER=admin
DB_PASSWORD=admin123
```

---

## Commandes principales / Key Commands

### Base de données (Docker PostgreSQL sur port 5433)
```bash
docker run --name postgres-fintech \
  -e POSTGRES_USER=admin \
  -e POSTGRES_PASSWORD=admin123 \
  -e POSTGRES_DB=fintech \
  -p 5433:5432 \
  -d postgres:15

# Initialiser le schéma
docker exec -i postgres-fintech psql -U admin -d fintech < schema.sql

# Charger les données de seed
docker exec -i postgres-fintech psql -U admin -d fintech < donnees.sql
```

### Entraînement du modèle ML
```bash
uv run python ml/fraud_model.py
```
Produit `ml/fraud_model.pkl` et enregistre l'expérience dans MLflow (`mlflow.db` / `mlruns/`).

### API FastAPI
```bash
uv run uvicorn api.main:app --reload --port 8001
# Swagger UI : http://localhost:8001/docs
```

### Dashboard Streamlit
```bash
uv run streamlit run dashboard/app.py --server.port 8501
# Requiert que l'API soit déjà lancée sur :8001
```

### MLflow UI
```bash
uv run mlflow ui --backend-store-uri sqlite:///mlflow.db
# http://localhost:5000
```

---

## Architecture

```
Transactions (PostgreSQL :5433)
        │
        ▼
ml/fraud_model.py  ──►  ml/fraud_model.pkl  (XGBoost + LabelEncoders)
        │                       │
        │               MLflow (mlflow.db / mlruns/)
        │
        ▼
domain/            — cœur métier, zéro dépendance externe
  entities.py         TransactionInput, FraudAssessment, RiskLevel, TransactionRecord, StatsSnapshot
  features.py          calculer_nuit / calculer_gros_montant / calculer_international
  ports.py              Protocols : FraudScorer, GenerateurRapport, TransactionRepository
  exceptions.py         ErreurScoring, ErreurPersistance

application/
  predict_fraud.py     PredictFraudUseCase — orchestre scorer + rapport LLM + persistence

infrastructure/     — adapters concrets des ports du domaine
  ml/xgboost_scorer.py                 XGBoostFraudScorer (charge ml/fraud_model.pkl)
  llm/openrouter_report_generator.py   OpenRouterReportGenerator (Claude Haiku via OpenRouter)
  persistence/postgres_repository.py   PostgresTransactionRepository (SQLAlchemy)

api/main.py  (FastAPI :8001) — composition root : construit les adapters, wire le use case
  ├── POST /predict  →  PredictFraudUseCase.executer() → réponse JSON
  ├── GET  /transactions  →  TransactionRepository.lister_recentes()
  └── GET  /stats         →  TransactionRepository.obtenir_statistiques()
        │
        ▼
dashboard/app.py  (Streamlit :8501)  — client HTTP externe, inchangé
  ├── KPIs via GET /stats
  ├── Table via GET /transactions
  └── Formulaire → POST /predict → affiche rapport LLM
```

### Architecture hexagonale (ports & adapters)

Packages à plat au niveau racine (pas de layout `src/`, cohérent avec la convention existante `api/`, `ml/`, `dashboard/`) :

- **`domain/`** : cœur métier pur (dataclasses, règles de calcul des features, niveaux de risque, ports définis comme `typing.Protocol`). Zéro dépendance vers FastAPI, SQLAlchemy, XGBoost ou OpenAI.
- **`application/`** : cas d'usage orchestrant les ports. Seul `PredictFraudUseCase` existe actuellement — les lectures simples (`/transactions`, `/stats`) passent directement par le port `TransactionRepository` sans use case intermédiaire (pas d'abstraction inutile).
- **`infrastructure/`** : adapters concrets — `XGBoostFraudScorer`, `OpenRouterReportGenerator`, `PostgresTransactionRepository`. Chacun implémente structurellement (via `Protocol`) le port correspondant du domaine.
- **`api/main.py`** : composition root — construit les adapters au démarrage, instancie le use case, expose les routes FastAPI, traduit les exceptions domaine (`ErreurScoring`, `ErreurPersistance`) en `HTTPException`.

### Points d'architecture importants

- **Modèle pickle** : `ml/fraud_model.pkl` contient un dict `{model, encoders, features}`, chargé par `infrastructure/ml/xgboost_scorer.py`. Les encoders (3 `LabelEncoder`) sont partagés entre l'entraînement et l'inférence ; `XGBoostFraudScorer.evaluer` gère les valeurs inconnues au moment de l'inférence en les ajoutant dynamiquement aux classes (`safe_encode`).

- **Features engineered** : `nuit` (heure ≤ 5), `gros_montant` (> 200 000 FCFA), `international` (origine ≠ destination) — calculées une seule fois dans `domain/features.py` et réutilisées à la fois par `ml/fraud_model.py` (entraînement) et `infrastructure/ml/xgboost_scorer.py` (inférence). Plus de duplication à synchroniser manuellement.

- **LLM via OpenRouter** : `infrastructure/llm/openrouter_report_generator.py` pointe sur `OPENROUTER_BASE_URL`. Le modèle utilisé est `anthropic/claude-haiku-4-5`. Les prompts sont en français. Un échec du LLM ne bloque jamais la prédiction (`PredictFraudUseCase` retombe sur un message de fallback).

- **Schéma DB** : `users → comptes → transactions → alertes_fraude`. `infrastructure/persistence/postgres_repository.py` insère toujours avec `compte_id=1` (valeur fixe — à paramétrer si multi-utilisateur).

- **Tests** : suite pytest couvrant `domain/`, `application/`, `infrastructure/` (adapters mockés — aucune dépendance externe requise) et `api/` (adapters mockés à la frontière). Lancer avec `uv run pytest tests/ -v`.

---

## Schéma de base de données

Tables : `users`, `comptes`, `transactions`, `alertes_fraude` — voir `schema.sql`.  
Données de seed : `donnees.sql` (5 utilisateurs, 5 comptes, 1000+ transactions simulées).
