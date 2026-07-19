"""
Tests de l'API FastAPI (composition root hexagonal).
Les adapters concrets (XGBoost, OpenRouter, Postgres) sont mockés au
chargement du module api.main : ces tests ne nécessitent ni modèle
entraîné, ni base Postgres, ni clé OpenRouter.

Lancer avec :  uv run pytest tests/ -v
"""
from datetime import datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from application.predict_fraud import PredictionResult
from domain.entities import FraudAssessment, RiskLevel, StatsSnapshot, TransactionRecord
from domain.exceptions import ErreurPersistance, ErreurScoring


@pytest.fixture
def client():
    with (
        patch("infrastructure.ml.xgboost_scorer.XGBoostFraudScorer.__init__", return_value=None),
        patch(
            "infrastructure.llm.openrouter_report_generator.OpenRouterReportGenerator.__init__",
            return_value=None,
        ),
        patch("sqlalchemy.create_engine"),
    ):
        from api.main import app

        yield TestClient(app)


def test_health(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_predict_structure(client):
    resultat = PredictionResult(
        evaluation=FraudAssessment(score=0.2, est_fraude=False, niveau_risque=RiskLevel.FAIBLE),
        rapport_llm="Rapport test",
    )

    with patch("api.main.predict_use_case") as mock_use_case:
        mock_use_case.executer.return_value = resultat

        response = client.post(
            "/predict",
            json={
                "montant": 50000,
                "heure": 10,
                "type_tx": "transfert",
                "pays_origine": "Senegal",
                "pays_destination": "Mali",
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["score_fraude"] == 0.2
    assert data["est_fraude"] == 0
    assert data["niveau_risque"] == "FAIBLE"
    assert data["rapport_llm"] == "Rapport test"


def test_predict_invalid_input(client):
    response = client.post(
        "/predict",
        json={
            "montant": -100,
            "heure": 25,
            "type_tx": "transfert",
            "pays_origine": "Senegal",
            "pays_destination": "Mali",
        },
    )
    assert response.status_code == 422


def test_predict_erreur_scoring_retourne_500(client):
    with patch("api.main.predict_use_case") as mock_use_case:
        mock_use_case.executer.side_effect = ErreurScoring("modèle indisponible")

        response = client.post(
            "/predict",
            json={
                "montant": 50000,
                "heure": 10,
                "type_tx": "transfert",
                "pays_origine": "Senegal",
                "pays_destination": "Mali",
            },
        )

    assert response.status_code == 500
    assert "Erreur lors de la prédiction" in response.json()["detail"]


def test_predict_erreur_persistance_retourne_500(client):
    with patch("api.main.predict_use_case") as mock_use_case:
        mock_use_case.executer.side_effect = ErreurPersistance("base indisponible")

        response = client.post(
            "/predict",
            json={
                "montant": 50000,
                "heure": 10,
                "type_tx": "transfert",
                "pays_origine": "Senegal",
                "pays_destination": "Mali",
            },
        )

    assert response.status_code == 500
    assert "Erreur base de données" in response.json()["detail"]


def test_get_transactions_retourne_les_transactions_recentes(client):
    with patch("api.main.repository") as mock_repository:
        mock_repository.lister_recentes.return_value = [
            TransactionRecord(
                id=1,
                nom="Awa",
                type_tx="transfert",
                montant=50000.0,
                pays_destination="Mali",
                heure=10,
                est_fraude=0,
                score_fraude=0.1,
                created_at=datetime(2026, 1, 1),
            )
        ]
        response = client.get("/transactions")

    assert response.status_code == 200
    data = response.json()
    assert data[0]["nom"] == "Awa"


def test_get_stats_retourne_les_kpis(client):
    with patch("api.main.repository") as mock_repository:
        mock_repository.obtenir_statistiques.return_value = StatsSnapshot(
            total_transactions=100,
            nb_fraudes=5,
            score_moyen=0.12,
            montant_fraude_fcfa=250000.0,
        )
        response = client.get("/stats")

    assert response.status_code == 200
    data = response.json()
    assert data["total_transactions"] == 100
