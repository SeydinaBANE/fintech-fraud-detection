# Fraud Detection — Fintech Afrique de l'Ouest

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi)
![XGBoost](https://img.shields.io/badge/XGBoost-3.2-orange)
![MLflow](https://img.shields.io/badge/MLflow-3.11-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.57-FF4B4B?logo=streamlit)

Système complet de détection de fraude financière pour le marché **Mobile Money** en Afrique de l'Ouest, combinant machine learning (XGBoost) et analyse IA (Claude Haiku).

---

## Contexte & problématique

Le Mobile Money (Orange Money, Wave, MTN MoMo) est le principal mode de paiement en Afrique de l'Ouest, mais reste exposé à la fraude internationale : transactions nocturnes vers des corridors à risque (Sénégal → Russie, Chine, Dubaï), montants anormaux pour le marché local. Ce système détecte ces patterns **en temps réel** et génère un rapport d'analyse en langage naturel via LLM.

---

## Demo

### Dashboard temps réel (Streamlit)
![Dashboard Streamlit](screenshots/dashboard.png)

### API REST documentée (Swagger UI)
![Swagger API](screenshots/api-swagger.png)

---

## Architecture

```
PostgreSQL (transactions)
        │
        ▼
ml/fraud_model.py ──► XGBoost + LabelEncoders ──► MLflow (tracking)
        │                     │
        │              ml/fraud_model.pkl
        │                     │
        ▼                     ▼
   domain/  (règles métier partagées : nuit, gros_montant, international)
                              │
                    infrastructure/  (adapters : XGBoost, OpenRouter, Postgres)
                              │
                       FastAPI :8001  (composition root)
                    ┌─────────┴──────────┐
              POST /predict          GET /stats
                    │                GET /transactions
           PredictFraudUseCase
                    │
           Claude Haiku (rapport LLM)
                    │
           Streamlit :8501 (dashboard)
```

Architecture hexagonale (ports & adapters) : `domain/` porte la logique métier pure, `application/` orchestre les cas d'usage, `infrastructure/` fournit les adapters concrets (ML, LLM, DB), `api/main.py` assemble le tout au démarrage. Détails dans `CLAUDE.md`.

---

## Stack technique

| Outil | Rôle |
|-------|------|
| **PostgreSQL** (Docker) | Stockage des transactions (users → comptes → transactions) |
| **XGBoost** | Classification binaire fraude/normal |
| **MLflow** | Tracking des expériences, versioning du modèle |
| **FastAPI** | API REST — predict / stats / transactions |
| **Claude Haiku** (OpenRouter) | Rapport d'analyse en langage naturel |
| **Streamlit** | Dashboard KPIs + formulaire de test en temps réel |

---

## Performances du modèle

Entraîné sur **1 012 transactions** (15,8 % de fraude, données simulées) :

| Métrique | Fraude | Normal |
|----------|--------|--------|
| Précision | ~0.89 | ~0.98 |
| Rappel | ~0.94 | ~0.96 |
| F1-score | ~0.91 | ~0.97 |
| **AUC-ROC** | **~0.97** | — |

> Dans la détection de fraude, le **rappel** prime sur la précision : mieux vaut bloquer une transaction légitime (faux positif) que laisser passer une fraude (faux négatif). Le modèle utilise `scale_pos_weight` calculé dynamiquement pour compenser le déséquilibre des classes (~5.7×).

**Features engineered :**
- `nuit` — transaction entre 0h et 5h
- `gros_montant` — montant > 200 000 FCFA
- `international` — pays origine ≠ pays destination

---

## Résultats

| Indicateur | Valeur |
|-----------|--------|
| Transactions analysées | 1 012 |
| Fraudes détectées | 160 (15,8 %) |
| Montant frauduleux bloqué | **13 850 759 FCFA** |

---

## Lancer le projet

### Prérequis
- Docker, Python 3.11+, [`uv`](https://docs.astral.sh/uv/), clé API [OpenRouter](https://openrouter.ai)

### 1. Environnement
```bash
git clone <repo-url>
cd project-fintech-fraud
cp .env.example .env
# Éditer .env et renseigner OPENROUTER_API_KEY
```

### 2. Base de données
```bash
docker run --name postgres-fintech \
  -e POSTGRES_USER=admin \
  -e POSTGRES_PASSWORD=admin123 \
  -e POSTGRES_DB=fintech \
  -p 5433:5432 \
  -d postgres:15

docker exec -i postgres-fintech psql -U admin -d fintech < schema.sql
docker exec -i postgres-fintech psql -U admin -d fintech < donnees.sql
```

### 3. Installer les dépendances
```bash
uv sync
```

### 4. Entraîner le modèle
```bash
uv run python ml/fraud_model.py
```

### 5. Lancer l'API et le dashboard
```bash
# Terminal 1
uv run uvicorn api.main:app --reload --port 8001

# Terminal 2
uv run streamlit run dashboard/app.py --server.port 8501
```

### MLflow UI (optionnel)
```bash
uv run mlflow ui --backend-store-uri sqlite:///mlflow.db
# → http://localhost:5000
```

---

## Endpoints API

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/` | GET | Statut de l'API |
| `/predict` | POST | Analyse + score XGBoost + rapport Claude Haiku |
| `/transactions` | GET | 20 dernières transactions |
| `/stats` | GET | KPIs globaux |

Documentation interactive : `http://localhost:8001/docs`

### Exemple `/predict`

**Requête :**
```json
{
  "montant": 950000,
  "heure": 3,
  "type_tx": "transfert",
  "pays_origine": "Senegal",
  "pays_destination": "Russie"
}
```

**Réponse :**
```json
{
  "score_fraude": 0.6712,
  "est_fraude": 1,
  "niveau_risque": "ÉLEVÉ",
  "rapport_llm": "## RAPPORT D'ANALYSE\n1. RÉSUMÉ : Transaction flaggée FRAUDE...\n2. FACTEURS DE RISQUE : Horaire nocturne (3h), montant élevé (950 000 FCFA), corridor Sénégal→Russie\n3. RECOMMANDATION : BLOQUER\n4. JUSTIFICATION : Convergence de trois indicateurs critiques..."
}
```

---

## Tests

```bash
uv run pytest tests/ -v
```

---

## Structure du projet

```
├── domain/                # Cœur métier (entities, features, ports) — zéro dépendance externe
├── application/           # Cas d'usage (PredictFraudUseCase)
├── infrastructure/        # Adapters concrets (XGBoost, OpenRouter, Postgres)
├── api/main.py            # API FastAPI — composition root (predict, stats, transactions)
├── dashboard/app.py       # Dashboard Streamlit
├── ml/fraud_model.py      # Pipeline ML : entraînement XGBoost + MLflow
├── tests/                 # Tests unitaires (domain, application, infrastructure, api, ml)
├── schema.sql             # Schéma PostgreSQL
├── donnees.sql            # Données de seed (1 012 transactions)
├── screenshots/           # Captures d'écran
└── .env.example           # Template variables d'environnement
```
