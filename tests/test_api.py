"""
Tests basiques de l'API FastAPI.
Prérequis : PostgreSQL lancé + ml/fraud_model.pkl présent.

Lancer avec :  uv run pytest tests/ -v
"""
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    # Patch du chargement du modèle et de la DB pour isoler les tests
    mock_model = MagicMock()
    mock_model.predict_proba.return_value = [[0.8, 0.2]]
    mock_model.predict.return_value = [0]

    mock_artefacts = {
        "model": mock_model,
        "encoders": (MagicMock(), MagicMock(), MagicMock()),
        "features": ["montant","heure","type_tx_enc","origine_enc","dest_enc","nuit","gros_montant","international"],
    }

    with patch("builtins.open", MagicMock()), \
         patch("pickle.load", return_value=mock_artefacts), \
         patch("os.path.exists", return_value=True), \
         patch("sqlalchemy.create_engine"):
        from api.main import app
        yield TestClient(app)


def test_health(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_predict_structure(client):
    with patch("api.main.encoder_transaction") as mock_enc, \
         patch("api.main.model") as mock_model, \
         patch("api.main.generer_rapport_llm", return_value="Rapport test"), \
         patch("api.main.engine") as mock_engine:

        import pandas as pd
        mock_enc.return_value = pd.DataFrame([{
            "montant": 50000, "heure": 10, "type_tx_enc": 0,
            "origine_enc": 0, "dest_enc": 0, "nuit": 0,
            "gros_montant": 0, "international": 0
        }])
        mock_model.predict_proba.return_value = [[0.8, 0.2]]
        mock_model.predict.return_value = [0]
        mock_engine.connect.return_value.__enter__ = MagicMock(return_value=MagicMock())
        mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)

        response = client.post("/predict", json={
            "montant": 50000,
            "heure": 10,
            "type_tx": "transfert",
            "pays_origine": "Senegal",
            "pays_destination": "Mali"
        })
        assert response.status_code == 200
        data = response.json()
        assert "score_fraude" in data
        assert "est_fraude" in data
        assert "niveau_risque" in data
        assert "rapport_llm" in data


def test_predict_invalid_input(client):
    response = client.post("/predict", json={
        "montant": -100,
        "heure": 25,
        "type_tx": "transfert",
        "pays_origine": "Senegal",
        "pays_destination": "Mali"
    })
    assert response.status_code == 422
