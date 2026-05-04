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
api/main.py  (FastAPI :8001)
  ├── POST /predict  →  encode → XGBoost → Claude Haiku (rapport LLM) → INSERT transactions
  ├── GET  /transactions  →  20 dernières (JOIN users/comptes)
  └── GET  /stats         →  KPIs agrégés
        │
        ▼
dashboard/app.py  (Streamlit :8501)
  ├── KPIs via GET /stats
  ├── Table via GET /transactions
  └── Formulaire → POST /predict → affiche rapport LLM
```

### Points d'architecture importants

- **Modèle pickle** : `ml/fraud_model.pkl` contient un dict `{model, encoders, features}`. Les encoders (3 `LabelEncoder`) sont partagés entre l'entraînement et l'inférence. La fonction `safe_encode` dans `api/main.py` gère les valeurs inconnues au moment de l'inférence en les ajoutant dynamiquement aux classes.

- **Features engineered** : `nuit` (heure ≤ 5), `gros_montant` (> 200 000 FCFA), `international` (origine ≠ destination) — calculées à la fois dans `fraud_model.py` et `api/main.py`; toute modification doit être synchronisée dans les deux fichiers.

- **LLM via OpenRouter** : le client `openai.OpenAI` pointe sur `OPENROUTER_BASE_URL`. Le modèle utilisé est `anthropic/claude-haiku-4-5`. Les prompts sont en français.

- **Schéma DB** : `users → comptes → transactions → alertes_fraude`. L'API insère toujours avec `compte_id=1` (valeur fixe — à paramétrer si multi-utilisateur).

- **Pas de tests automatisés** actuellement dans le projet.

---

## Schéma de base de données

Tables : `users`, `comptes`, `transactions`, `alertes_fraude` — voir `schema.sql`.  
Données de seed : `donnees.sql` (5 utilisateurs, 5 comptes, 1000+ transactions simulées).
